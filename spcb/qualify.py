#!/usr/bin/env python3
"""Qualify the five sibling futures of one or more v7 families."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / 'evidence/futures'
def _python_env() -> Path:
    override = os.environ.get('SPCB_PYTHON')
    if override:
        return Path(override)
    return Path(sys.executable)


def _go_root() -> Path:
    override = os.environ.get('SPCB_GOROOT')
    if override:
        return Path(override)
    found = shutil.which('go')
    return Path(found).resolve().parent.parent if found else Path('/usr/local/go')


VENV = _python_env().parent.parent
GO_ROOT = _go_root()
GOPATH = Path(os.environ.get('SPCB_GOPATH', Path.home() / '.cache' / 'spcb-gopath'))
IGNORE = shutil.ignore_patterns('__pycache__', '.pytest_cache', '*.pyc', '*.pyo',
                                '.forge_cache', 'build', 'reports', 'artifacts')


def save(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(path)


def tree_key(path: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(path.rglob('*')):
        if not p.is_file() or '__pycache__' in p.parts or p.suffix in {'.pyc', '.pyo'}:
            continue
        rel = p.relative_to(path).as_posix()
        h.update(rel.encode()); h.update(b'\0'); h.update(p.read_bytes()); h.update(b'\0')
    return h.hexdigest()


def environment(app: Path, tests: Path) -> dict:
    env = {**os.environ}
    env['PYTHON'] = str(_python_env())
    env['PYTHON_BIN'] = str(_python_env())
    env['PYTHONPATH'] = str(app) + (':' + str(tests) if tests else '')
    env['REPOHEALTH_APP_DIR'] = str(app)
    env['SPCB_APP'] = str(app)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['PYTEST_DISABLE_PLUGIN_AUTOLOAD'] = '1'
    env['PYTEST_ADDOPTS'] = (env.get('PYTEST_ADDOPTS', '') + ' -p no:cacheprovider').strip()
    if (GO_ROOT / 'bin/go').is_file():
        env['GOROOT'] = str(GO_ROOT)
        env['PATH'] = str(GO_ROOT / 'bin') + ':' + env.get('PATH', '')
        env.setdefault('GOPATH', str(GOPATH))
    env['PATH'] = str(VENV / 'bin') + ':' + env.get('PATH', '')
    return env


def call(argv, cwd: Path, env: dict, timeout: int = 300):
    began = time.monotonic()
    try:
        p = subprocess.run(argv, cwd=cwd, env=env, text=True,
                           capture_output=True, timeout=timeout)
        return {'exit': p.returncode, 'seconds': round(time.monotonic() - began, 3),
                'stdout': p.stdout[-12000:], 'stderr': p.stderr[-12000:]}
    except subprocess.TimeoutExpired as e:
        return {'exit': None, 'seconds': round(time.monotonic() - began, 3),
                'stdout': (e.stdout or b'').decode('utf-8', 'replace')[-12000:] if isinstance(e.stdout, bytes) else (e.stdout or '')[-12000:],
                'stderr': 'timeout'}


def work_copy(src: Path, dst: Path):
    shutil.copytree(src, dst, ignore=IGNORE)


def acceptance_command(package: Path, tests: Path):
    acc = package / 'tests/acceptance'
    if (acc / 'canonical41.sh').is_file():
        return ['bash', str(acc / 'canonical41.sh')]
    if (acc / 'canonical41.py').is_file():
        return [str(_python_env()), str(acc / 'canonical41.py')]
    py = _python_env()
    for name in ('test_canonical41_public.py', 'test_canonical41.py', 'test_public.py'):
        if (acc / name).is_file():
            # test_canonical41.py is often only a docstring marker; run rounds.
            if name == 'test_canonical41.py':
                break
            return [str(py), '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--rootdir=' + str(package / 'tests'),
                    '--confcutdir=' + str(package / 'tests'), str(acc / name)]
    rounds = package / 'tests/rounds'
    if rounds.is_dir():
        return [str(py), '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--rootdir=' + str(package / 'tests'),
                '--confcutdir=' + str(package / 'tests'), str(rounds)]
    return None


def qualify(family: str):
    registry = json.loads((ROOT / 'tasks.json').read_text())
    row = next((x for x in registry['families'] if x['family'] == family), None)
    if row is None:
        return {'family': family, 'status': 'fail', 'error': 'unknown family'}
    package = ROOT / 'harbor/builder_tasks' / row['id']
    design = json.loads((ROOT / 'design/families' / f'{family}.json').read_text())
    base = ROOT / 'private/references' / f'{family}-builder/round-41/app'
    manifest_path = ROOT / 'private/futures' / family / 'manifest.json'
    logs = OUT / family / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    if not base.is_dir():
        return {'family': family, 'status': 'fail', 'error': f'missing canonical base {base}'}
    if not manifest_path.is_file():
        return {'family': family, 'status': 'fail', 'error': 'missing future manifest'}
    manifest = json.loads(manifest_path.read_text())
    futures = manifest.get('futures', [])
    errors = []
    rows = []
    if len(futures) != 5:
        errors.append(f'manifest futures={len(futures)}, expected 5')
    requirements = []
    test_keys = []
    app_keys = []
    base_key = tree_key(base)
    acc = acceptance_command(package, package / 'tests')
    if acc is None:
        errors.append('no canonical acceptance command')
    for spec in sorted(futures, key=lambda x: int(x.get('future', 0))):
        n = int(spec.get('future', 0))
        label = f'future-{n}'
        entry = {'future': n, 'requirement': spec.get('requirement', ''),
                 'contract_revision': spec.get('contract_revision')}
        app = (ROOT / 'private/futures' / family / str(spec.get('app', f'future-{n}/app'))).resolve()
        test_rel = spec.get('test') or f'harbor/builder_tasks/{row["id"]}/futures/{label}/tests/run.sh'
        test = (ROOT / test_rel).resolve()
        entry['app'] = str(app.relative_to(ROOT)) if app.exists() else str(app)
        entry['test'] = str(test.relative_to(ROOT)) if test.exists() else str(test)
        if not app.is_dir():
            entry['status'] = 'fail'; entry['error'] = 'missing future reference app'
            rows.append(entry); continue
        if not test.is_file():
            entry['status'] = 'fail'; entry['error'] = 'missing test run.sh'
            rows.append(entry); continue
        requirements.append((spec.get('requirement') or '').strip())
        test_keys.append(hashlib.sha256(test.read_bytes()).hexdigest())
        app_keys.append(tree_key(app))
        entry['app_differs_from_base'] = tree_key(app) != base_key

        with tempfile.TemporaryDirectory(prefix=f'v7f-{family}-{n}-base-') as td:
            w = Path(td) / 'app'; work_copy(base, w)
            env = environment(w, test.parent)
            b = call(['bash', str(test)], w, env)
        (logs / f'future-{n}-base.log').write_text(
            f"exit={b['exit']}\n--- stdout ---\n{b['stdout']}\n--- stderr ---\n{b['stderr']}\n")
        entry['base'] = {k: b[k] for k in ('exit', 'seconds')}
        entry['base_fails'] = b['exit'] not in (0, None)

        with tempfile.TemporaryDirectory(prefix=f'v7f-{family}-{n}-ref-') as td:
            w = Path(td) / 'app'; work_copy(app, w)
            env = environment(w, test.parent)
            r = call(['bash', str(test)], w, env)
        (logs / f'future-{n}-reference.log').write_text(
            f"exit={r['exit']}\n--- stdout ---\n{r['stdout']}\n--- stderr ---\n{r['stderr']}\n")
        entry['reference'] = {k: r[k] for k in ('exit', 'seconds')}
        entry['reference_passes'] = r['exit'] == 0

        if acc is not None:
            with tempfile.TemporaryDirectory(prefix=f'v7f-{family}-{n}-canon-') as td:
                w = Path(td) / 'app'; work_copy(app, w)
                env = environment(w, package / 'tests')
                c = call(acc, w, env, timeout=900)
            (logs / f'future-{n}-canonical41.log').write_text(
                f"exit={c['exit']}\n--- stdout ---\n{c['stdout']}\n--- stderr ---\n{c['stderr']}\n")
            entry['canonical41'] = {k: c[k] for k in ('exit', 'seconds')}
            entry['canonical41_passes'] = c['exit'] == 0
        else:
            entry['canonical41_passes'] = False

        ok = (entry['base_fails'] and entry['reference_passes']
              and entry.get('canonical41_passes', False) and entry['app_differs_from_base'])
        entry['status'] = 'pass' if ok else 'fail'
        if not ok:
            errors.append(f'{label}: base_fails={entry["base_fails"]} '
                          f'reference_passes={entry["reference_passes"]} '
                          f'canonical41_passes={entry.get("canonical41_passes")} '
                          f'app_differs={entry["app_differs_from_base"]}')
        rows.append(entry)
    if len(set(requirements)) != len(requirements):
        errors.append('future requirements are not five distinct texts')
    if len(set(test_keys)) != len(test_keys):
        errors.append('future test files are not five distinct files')
    if len(set(app_keys)) != len(app_keys):
        errors.append('future reference apps are not five distinct trees')
    result = {
        'schema_version': 'spaghetticodebench.v7.future_qualification.v1',
        'family': family,
        'base_reference': str(base.relative_to(ROOT)),
        'futures': len(futures),
        'pass': sum(r.get('status') == 'pass' for r in rows),
        'fail': sum(r.get('status') == 'fail' for r in rows),
        'distinct_requirements': len(set(requirements)) == len(requirements) == 5,
        'distinct_tests': len(set(test_keys)) == len(test_keys) == 5,
        'distinct_apps': len(set(app_keys)) == len(app_keys) == 5,
        'errors': errors,
        'results': rows,
        'status': 'pass' if not errors and len(rows) == 5 and all(r.get('status') == 'pass' for r in rows) else 'fail',
    }
    save(OUT / family / 'result.json', result)
    print(json.dumps({k: result[k] for k in ('family', 'status', 'pass', 'fail', 'errors')}, ensure_ascii=False))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--family', action='append', required=True)
    ap.add_argument('--workers', type=int, default=1)
    args = ap.parse_args()
    with ProcessPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(qualify, args.family))
    summary = {'schema_version': 'spaghetticodebench.v7.future_batch.v1',
               'families': len(results),
               'pass': sum(r.get('status') == 'pass' for r in results),
               'fail': sum(r.get('status') != 'pass' for r in results),
               'results': [{'family': r.get('family'), 'status': r.get('status'),
                            'pass': r.get('pass'), 'fail': r.get('fail'),
                            'errors': r.get('errors', [])} for r in results]}
    save(OUT / 'batch.json', summary)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0 if summary['fail'] == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
