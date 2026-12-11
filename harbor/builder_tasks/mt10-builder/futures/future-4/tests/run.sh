#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
"$PYTHON" - <<'PY'
import io
import json
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import profilerpt as p

FORMATS = ('text', 'json', 'speedscope')


def frame(function, file, line, time):
    return {'function': function, 'file': file, 'line': line, 'time': time}


REPORT = {'frames': [frame('main', 'app.py', 1, 2), frame('work', 'lib.py', 2, 1)]}


def expect(exc, fn, label):
    try:
        fn()
    except exc:
        return
    raise AssertionError(f'{label}: expected {exc.__name__}')


with tempfile.TemporaryDirectory() as td:
    td = Path(td)

    # ---- write_report ---------------------------------------------------------
    for fmt in FORMATS:
        # Dry run into a destination whose directory does not exist yet.
        target = td / f'{fmt}-new' / 'deep' / 'out.txt'
        result = p.write_report(target, REPORT, fmt, dry_run=True)
        assert Path(result) == target, (fmt, result)
        assert not target.exists(), f'{fmt}: dry run created the file'
        assert not (td / f'{fmt}-new').exists(), f'{fmt}: dry run created directories'

        # Same call without dry_run (explicit False) really writes.
        result = p.write_report(target, REPORT, fmt, dry_run=False)
        assert Path(result) == target and target.is_file(), fmt
        written = target.read_text(encoding='utf-8')
        assert written.strip(), fmt
        if fmt == 'json':
            assert json.loads(written)['frames'] == REPORT['frames']
        default_result = p.write_report(td / f'{fmt}-default.txt', REPORT, fmt)
        assert Path(default_result) == td / f'{fmt}-default.txt'

        # Dry run over an existing file never touches it.
        existing = td / f'{fmt}-existing.txt'
        existing.write_bytes(b'KEEP')
        assert Path(p.write_report(existing, REPORT, fmt, dry_run=True)) == existing
        assert existing.read_bytes() == b'KEEP', f'{fmt}: dry run replaced an existing file'
        assert Path(p.write_report(existing, REPORT, fmt, dry_run=True, exclusive=False)) == existing
        assert existing.read_bytes() == b'KEEP'
        expect(FileExistsError, lambda: p.write_report(existing, REPORT, fmt, exclusive=True, dry_run=True),
               f'{fmt} exclusive dry run on an existing file')
        assert existing.read_bytes() == b'KEEP', f'{fmt}: exclusive dry run modified the file'
        expect(FileExistsError, lambda: p.write_report(existing, REPORT, fmt, exclusive=True),
               f'{fmt} exclusive real write on an existing file')
        assert existing.read_bytes() == b'KEEP'
        # A real default write still replaces it.
        p.write_report(existing, REPORT, fmt)
        assert existing.read_bytes() != b'KEEP'

        # A dry run does not use up exclusivity.
        fresh = td / f'{fmt}-fresh.txt'
        assert Path(p.write_report(fresh, REPORT, fmt, exclusive=True, dry_run=True)) == fresh
        assert not fresh.exists()
        assert Path(p.write_report(fresh, REPORT, fmt, exclusive=True)) == fresh and fresh.is_file()
        before = fresh.read_bytes()
        expect(FileExistsError, lambda: p.write_report(fresh, REPORT, fmt, exclusive=True), f'{fmt} second exclusive write')
        assert fresh.read_bytes() == before

        # Invalid dry_run values.
        for bad in (0, 1, 'yes', None, []):
            guarded = td / f'{fmt}-guard' / 'out.txt'
            expect(ValueError, lambda bad=bad: p.write_report(guarded, REPORT, fmt, dry_run=bad),
                   f'{fmt} dry_run={bad!r}')
            assert not guarded.exists() and not guarded.parent.exists(), f'{fmt} dry_run={bad!r} wrote something'

    # Unknown format fails during a dry run just as in a real run.
    for dry in (True, False):
        missing = td / f'xml-{dry}' / 'out.txt'
        expect(ValueError, lambda dry=dry, missing=missing: p.write_report(missing, REPORT, 'xml', dry_run=dry),
               f'unknown format dry_run={dry}')
        assert not missing.exists() and not missing.parent.exists()

    # ---- CLI -------------------------------------------------------------------
    parser = p.build_parser()
    assert parser.parse_args(['in.json']).dry_run is False
    assert parser.parse_args(['in.json', '--dry-run']).dry_run is True
    assert parser.parse_args(['in.json', '--dry-run', '-o', 'out.txt']).dry_run is True
    assert parser.parse_args(['in.json', '--dry-run', '-o', 'out.txt']).output == 'out.txt'

    src = td / 'in.json'
    src.write_text(json.dumps(REPORT), encoding='utf-8')

    def run(argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = p.main([str(src), *argv])
        return code, buffer.getvalue()

    counter = 0
    for fmt in FORMATS:
        for extra in ([], ['--summary'], ['--function', 'main'], ['--top', '1', '--summary']):
            counter += 1
            argv = ['--format', fmt, *extra]

            # Standard output: silent dry run, noisy real run.
            code, out = run([*argv, '--dry-run'])
            assert code == 0 and out == '', (argv, code, out)
            code, out = run(argv)
            assert code == 0 and out.strip(), (argv, code, out)

            # Output file: nothing is created (not even directories) by a dry run.
            nested = td / f'cli-{counter}' / 'deeper' / 'out.txt'
            code, out = run([*argv, '-o', str(nested), '--dry-run'])
            assert code == 0 and out == '', (argv, code, out)
            assert not nested.exists() and not nested.parent.exists() and not (td / f'cli-{counter}').exists(), argv
            code, out = run([*argv, '--output', str(nested), '--dry-run'])
            assert code == 0 and out == '' and not nested.parent.exists(), argv

            # An existing output file keeps its bytes under a dry run, and changes under a real run.
            target = td / f'cli-existing-{counter}.txt'
            target.write_bytes(b'KEEP')
            code, out = run([*argv, '-o', str(target), '--dry-run'])
            assert code == 0 and out == '' and target.read_bytes() == b'KEEP', argv
            code, out = run([*argv, '-o', str(target)])
            assert code == 0 and target.read_bytes() != b'KEEP', argv

    # Errors raised by a real run are raised by the dry run too, and nothing is produced.
    broken = td / 'broken.json'
    broken.write_text('{', encoding='utf-8')
    invalid_frame = td / 'invalid.json'
    invalid_frame.write_text(json.dumps({'frames': [frame('', 'x.py', 1, 1)]}), encoding='utf-8')
    for name, path in (('broken', broken), ('missing', td / 'absent.json'), ('invalid-frame', invalid_frame)):
        for extra in ([], ['--summary'], ['--format', 'json']):
            for dry in ([], ['--dry-run']):
                out_file = td / f'err-{name}-{len(extra)}-{len(dry)}.txt'
                buffer = io.StringIO()
                with redirect_stdout(buffer):
                    try:
                        p.main([str(path), *extra, *dry, '-o', str(out_file)])
                    except ValueError as exc:
                        if name != 'invalid-frame':
                            assert str(exc).startswith('cannot load report'), (name, exc)
                    else:
                        raise AssertionError(f'{name} {extra} {dry}: expected ValueError')
                assert buffer.getvalue() == '' and not out_file.exists(), (name, extra, dry)
print('future-4 ok')
PY
