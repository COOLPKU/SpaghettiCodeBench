#!/usr/bin/env bash
# Future 3: --output/--history are committed together and never clobber an input.
set -euo pipefail
APP=$PWD
PY=${PYTHON:-python3}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
make -s -C "$APP" numsim >/dev/null
export NUM=$APP/numsim TMP

"$PY" - <<'PY'
import hashlib
import math
import os
import subprocess

NUM = os.environ['NUM']
TMP = os.environ['TMP']
counter = [0]


def fresh_dir(files=None):
    counter[0] += 1
    d = os.path.join(TMP, 'run%d' % counter[0])
    os.mkdir(d)
    for name, data in (files or {}).items():
        with open(os.path.join(d, name), 'wb') as f:
            f.write(data)
    return d


def listing(d):
    return sorted(os.listdir(d))


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def write_text(name, text):
    p = os.path.join(TMP, name)
    with open(p, 'w') as f:
        f.write(text)
    return p


def write_vec(name, values):
    return write_text(name, '%%%%MatrixMarket matrix array real general\n%d 1\n' % len(values)
                      + ''.join(repr(float(v)) + '\n' for v in values))


def sha(p):
    return hashlib.sha256(read(p)).hexdigest()


def run(args, out=None, hist=None):
    extra = []
    if out:
        extra += ['--output', out]
    if hist:
        extra += ['--history', hist]
    return subprocess.run([NUM] + args + extra, capture_output=True, text=True)


# ------------------------------------------------------------------ scenarios
A = [[5, -1, 0, -2], [-1, 4, -1, 0], [0, -1, 6, -1], [-2, 0, -1, 7]]
entries = [(i + 1, k + 1, A[i][k]) for i in range(4) for k in range(4) if A[i][k]]
a_path = write_text('A.mtx', '%%%%MatrixMarket matrix coordinate real general\n4 4 %d\n' % len(entries)
                    + ''.join('%d %d %g\n' % e for e in entries))
b_path = write_vec('b.mtx', [-3.0, 8.0, -11.0, 20.0])
b_short = write_vec('b_short.mtx', [1.0, 2.0, 3.0])

star = {(1, 1): 1.0, (1, 2): 2.0, (2, 1): 3.0, (2, 2): 4.0}
source = [0.0] * 16
for (i, j), v in star.items():
    source[i * 4 + j] = v
source_path = write_vec('source.mtx', source)
source_short = write_vec('source_short.mtx', source[:15])
sides = {name: write_vec('bc_%s.mtx' % name, [0.0] * 4) for name in ('left', 'right', 'bottom', 'top')}


def sparse(precond, rhs=b_path):
    return ['sparse-solve', '--input', a_path, '--rhs', rhs, '--solver', 'cg',
            '--precond', precond, '--tol', '1e-9', '--maxiter', '50']


def poisson(src=source_path):
    return ['poisson', '--nx', '4', '--ny', '4', '--x0', '0', '--x1', '3', '--y0', '0', '--y1', '3',
            '--source', src] + [arg for name in sides
                                for arg in ('--bc-' + name, 'dirichlet:' + sides[name])] + \
           ['--solver', 'jacobi', '--tol', '1e-8', '--maxiter', '500']


scenarios = [
    ('sparse-none', sparse('none'), sparse('none', b_short), [a_path, b_path]),
    ('sparse-jacobi', sparse('jacobi'), sparse('jacobi', b_short), [a_path, b_path]),
    ('poisson-jacobi', poisson(), poisson(source_short), [source_path] + list(sides.values())),
]


def report_ok(result):
    keys = {line.partition(': ')[0] for line in result.stdout.splitlines()}
    return {'converged', 'iterations', 'residual', 'reason'} <= keys


def no_report(result):
    return 'converged:' not in result.stdout and 'iterations:' not in result.stdout


for name, command, bad_command, inputs in scenarios:
    # 1. Each file alone: the canonical solution and history.
    d = fresh_dir()
    solo = run(command, os.path.join(d, 'o'))
    assert solo.returncode == 0 and report_ok(solo), (name, solo.stderr)
    assert listing(d) == ['o'], (name, listing(d))
    solo_out = read(os.path.join(d, 'o'))
    d = fresh_dir()
    solo = run(command, hist=os.path.join(d, 'h'))
    assert solo.returncode == 0 and report_ok(solo), (name, solo.stderr)
    assert listing(d) == ['h'], (name, listing(d))
    solo_hist = read(os.path.join(d, 'h'))
    values = [float(v) for v in solo_hist.split()]
    assert values and all(math.isfinite(v) for v in values), (name, solo_hist)
    lines = [l for l in solo_out.decode().splitlines() if l.strip() and not l.startswith('%')]
    assert len(lines) > 1 and all(math.isfinite(float(v)) for v in lines[1:]), (name, solo_out)

    # 2. Both files together: same bytes, nothing else left in the directory.
    d = fresh_dir()
    both = run(command, os.path.join(d, 'o'), os.path.join(d, 'h'))
    assert both.returncode == 0 and report_ok(both), (name, both.stderr)
    assert read(os.path.join(d, 'o')) == solo_out and read(os.path.join(d, 'h')) == solo_hist, name
    assert listing(d) == ['h', 'o'], (name, listing(d))

    # 3. Existing result files are replaced; bystanders are untouched.
    d = fresh_dir({'o': b'old solution\n', 'h': b'old history\n', 'keep.txt': b'keep\n'})
    again = run(command, os.path.join(d, 'o'), os.path.join(d, 'h'))
    assert again.returncode == 0 and report_ok(again), (name, again.stderr)
    assert read(os.path.join(d, 'o')) == solo_out and read(os.path.join(d, 'h')) == solo_hist, name
    assert read(os.path.join(d, 'keep.txt')) == b'keep\n'
    assert listing(d) == ['h', 'keep.txt', 'o'], (name, listing(d))

    # 4. One unwritable destination: nothing is created or modified, no report.
    missing = 'nodir'
    d = fresh_dir()
    result = run(command, os.path.join(d, 'o'), os.path.join(d, missing, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert listing(d) == [], (name, 'solution left behind', listing(d))
    d = fresh_dir()
    result = run(command, os.path.join(d, missing, 'o'), os.path.join(d, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert listing(d) == [], (name, 'history left behind', listing(d))
    d = fresh_dir({'o': b'old solution\n', 'h': b'old history\n'})
    result = run(command, os.path.join(d, 'o'), os.path.join(d, missing, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert read(os.path.join(d, 'o')) == b'old solution\n', (name, 'solution replaced')
    assert read(os.path.join(d, 'h')) == b'old history\n'
    assert listing(d) == ['h', 'o'], (name, listing(d))
    result = run(command, os.path.join(d, missing, 'o'), os.path.join(d, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert read(os.path.join(d, 'h')) == b'old history\n', (name, 'history replaced')
    assert read(os.path.join(d, 'o')) == b'old solution\n'
    assert listing(d) == ['h', 'o'], (name, listing(d))
    d = fresh_dir()
    result = run(command, os.path.join(d, missing, 'o'), os.path.join(d, missing, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert listing(d) == []

    # 5. An input error leaves existing result files alone, as before.
    d = fresh_dir({'o': b'old solution\n', 'h': b'old history\n'})
    result = run(bad_command, os.path.join(d, 'o'), os.path.join(d, 'h'))
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert read(os.path.join(d, 'o')) == b'old solution\n' and read(os.path.join(d, 'h')) == b'old history\n'
    assert listing(d) == ['h', 'o'], (name, listing(d))

    # 6. A result file may not be an input file, nor the other result file.
    fingerprints = {p: sha(p) for p in inputs}
    for victim in inputs:
        d = fresh_dir()
        result = run(command, victim, os.path.join(d, 'h'))
        assert result.returncode != 0 and no_report(result), (name, 'output over input', victim)
        assert listing(d) == [], (name, 'history written', listing(d))
        result = run(command, os.path.join(d, 'o'), victim)
        assert result.returncode != 0 and no_report(result), (name, 'history over input', victim)
        assert listing(d) == [], (name, 'solution written', listing(d))
        assert fingerprints == {p: sha(p) for p in inputs}, (name, 'an input was modified', victim)
    d = fresh_dir()
    same = os.path.join(d, 'both')
    result = run(command, same, same)
    assert result.returncode != 0 and no_report(result), (name, result.stdout)
    assert listing(d) == [], (name, listing(d))
    d = fresh_dir({'both': b'old\n'})
    same = os.path.join(d, 'both')
    result = run(command, same, same)
    assert result.returncode != 0 and read(same) == b'old\n', (name, 'same path twice')
print('ok')
PY
