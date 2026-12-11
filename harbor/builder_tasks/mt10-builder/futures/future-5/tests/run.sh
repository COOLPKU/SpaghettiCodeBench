#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
"$PYTHON" - <<'PY'
import copy
import io
import json
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import profilerpt as p


def frame(function, file, line, time):
    return {'function': function, 'file': file, 'line': line, 'time': time}


F1 = frame('main', 'src/app.py', 1, 5)
F2 = frame('work', 'src/lib.py', 2, 3)
F3 = frame('work', 'src/app.py', 3, 1)
F4 = frame('idle', 'docs/readme.md', 4, 2)
F5 = frame('main', 'src/lib.py', 5, 1)
FRAMES = [F1, F2, F3, F4, F5]
REPORT = {'frames': FRAMES}


def expect_value_error(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f'{label}: expected ValueError')


# ---- filter_report (library) --------------------------------------------------
snapshot = copy.deepcopy(REPORT)
library = [
    ({}, [F1, F2, F3, F4, F5]),
    ({'function': 'work'}, [F2, F3]),
    ({'function': 'absent'}, []),
    ({'file': 'lib.py'}, [F2, F5]),
    ({'file': '.md'}, [F4]),
    ({'file': 'src/app.py'}, [F1, F3]),
    ({'file': 'nothing.py'}, []),
    ({'min_time': 2}, [F1, F2, F4]),
    ({'min_time': 2.0}, [F1, F2, F4]),
    ({'min_time': 0}, [F1, F2, F3, F4, F5]),
    ({'min_time': 0.0}, [F1, F2, F3, F4, F5]),
    ({'min_time': 3}, [F1, F2]),
    ({'min_time': 5.5}, []),
    ({'function': 'work', 'min_time': 2}, [F2]),
    ({'function': 'work', 'file': 'app.py'}, [F3]),
    ({'function': 'main', 'file': 'lib.py'}, [F5]),
    ({'file': 'lib.py', 'min_time': 2}, [F2]),
    ({'top': 1}, [F1, F5]),
    ({'top': 2}, [F1, F2, F3, F5]),
    ({'top': 0}, []),
    ({'top': 10}, [F1, F2, F3, F4, F5]),
    # ranking happens after the frame selections
    ({'file': 'lib.py', 'top': 1}, [F2]),
    ({'min_time': 2, 'top': 1}, [F1]),
    ({'min_time': 2, 'top': 2}, [F1, F2]),
    ({'function': 'main', 'file': 'app.py', 'min_time': 1, 'top': 1}, [F1]),
    ({'function': 'work', 'file': 'lib.py', 'min_time': 3, 'top': 5}, [F2]),
]
for kwargs, expected in library:
    result = p.filter_report(REPORT, **kwargs)
    assert result['frames'] == expected, (kwargs, result['frames'], expected)
    assert result is not REPORT and result['frames'] is not REPORT['frames'], kwargs
    assert REPORT == snapshot, f'filter_report mutated its input for {kwargs}'
    if result['frames']:
        result['frames'].append('sentinel')
        assert REPORT == snapshot, 'result frames list is shared with the source report'
assert p.filter_report({'frames': []}, file='x', min_time=1, top=3)['frames'] == []

for bad in (-1, -0.5, float('nan'), float('inf'), float('-inf'), True, False, '1', [1]):
    expect_value_error(lambda bad=bad: p.filter_report(REPORT, min_time=bad), f'filter_report min_time={bad!r}')
for bad in (-1, True, False, 1.5, '1', [1]):
    expect_value_error(lambda bad=bad: p.filter_report(REPORT, top=bad), f'filter_report top={bad!r}')
assert REPORT == snapshot

# Published selection helpers are unchanged.
assert p.filter_function(REPORT, 'work')['frames'] == [F2, F3]
assert p.filter_file(REPORT, 'lib.py')['frames'] == [F2, F5]
assert p.filter_min_time(REPORT, 2)['frames'] == [F1, F2, F4]
assert p.function_summary(REPORT) == [('main', 6), ('work', 4), ('idle', 2)]

# ---- CLI --------------------------------------------------------------------------------
parser = p.build_parser()
defaults = parser.parse_args(['in.json'])
assert defaults.file is None and defaults.min_time is None
assert parser.parse_args(['in.json', '--file', 'x.py']).file == 'x.py'
assert parser.parse_args(['in.json', '--min-time', '1.5']).min_time == 1.5
assert parser.parse_args(['in.json', '--min-time', '2']).min_time == 2
assert parser.parse_args(['in.json', '--file', 'lib.py', '--min-time', '0', '--function', 'work', '--top', '1']).top == 1

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / 'in.json'
    src.write_text(json.dumps(REPORT), encoding='utf-8')

    def cli(*argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            assert p.main([str(src), *argv]) == 0
        return [line.strip() for line in buffer.getvalue().splitlines() if line.strip()]

    ALL = ['main: 6', 'work: 4', 'idle: 2']
    table = [
        ([], ALL),
        (['--min-time', '0'], ALL),
        (['--file', 'lib.py'], ['work: 3', 'main: 1']),
        (['--file', '.md'], ['idle: 2']),
        (['--file', 'src/app.py'], ['main: 5', 'work: 1']),
        (['--file', 'nothing.py'], []),
        (['--min-time', '2'], ['main: 5', 'work: 3', 'idle: 2']),
        (['--min-time', '2.5'], ['main: 5', 'work: 3']),
        (['--min-time', '3'], ['main: 5', 'work: 3']),
        (['--min-time', '5.5'], []),
        (['--file', 'lib.py', '--min-time', '2'], ['work: 3']),
        (['--function', 'work', '--min-time', '2'], ['work: 3']),
        (['--function', 'work', '--file', 'app.py'], ['work: 1']),
        (['--function', 'main', '--file', 'lib.py'], ['main: 1']),
        (['--top', '1'], ['main: 6']),
        (['--file', 'lib.py', '--top', '1'], ['work: 3']),
        (['--min-time', '2', '--top', '1'], ['main: 5']),
        (['--min-time', '2', '--top', '2'], ['main: 5', 'work: 3']),
        (['--file', 'src/lib.py', '--min-time', '1', '--top', '1'], ['work: 3']),
        (['--function', 'main', '--file', 'app.py', '--min-time', '1', '--top', '1'], ['main: 5']),
    ]
    for argv, expected in table:
        assert cli('--summary', *argv) == expected, (argv, cli('--summary', *argv), expected)

    # Same selections through the library: CLI summary == summary of filter_report.
    for kwargs, argv in (
        ({'file': 'lib.py', 'top': 1}, ['--file', 'lib.py', '--top', '1']),
        ({'min_time': 2, 'top': 2}, ['--min-time', '2', '--top', '2']),
        ({'function': 'work', 'file': 'app.py'}, ['--function', 'work', '--file', 'app.py']),
    ):
        expected = [f'{name}: {time}' for name, time in p.function_summary(p.filter_report(REPORT, **kwargs))]
        assert cli('--summary', *argv) == expected, (argv, expected)

    # Output file carries the same selection.
    for index, (argv, expected) in enumerate(table[:12]):
        out = td / f'out-{index}.txt'
        assert p.main([str(src), '--summary', *argv, '-o', str(out)]) == 0
        written = [line.strip() for line in out.read_text(encoding='utf-8').splitlines() if line.strip()]
        assert written == expected, (argv, written, expected)

    # Frame rendering (no --summary) honors the same selection.
    text = '\n'.join(cli('--file', '.md')).lower()
    assert 'idle' in text and 'main' not in text and 'work' not in text, text
    text = '\n'.join(cli('--min-time', '4')).lower()
    assert 'main' in text and 'work' not in text and 'idle' not in text, text
    for fmt in ('text', 'json', 'speedscope'):
        text = '\n'.join(cli('--format', fmt, '--file', 'lib.py', '--min-time', '2')).lower()
        assert 'work' in text and 'main' not in text and 'idle' not in text, (fmt, text)

    # Usage errors: rejected before anything is printed or written.
    for bad in ('-1', '-0.5', 'nan', 'inf', '-inf', 'abc', ''):
        for extra in ([], ['--summary']):
            out = td / f'bad-{abs(hash((bad, tuple(extra))))}.txt'
            stdout, stderr = io.StringIO(), io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr):
                try:
                    p.main([str(src), *extra, '--min-time', bad, '-o', str(out)])
                except (SystemExit, ValueError):
                    pass
                else:
                    raise AssertionError(f'--min-time {bad!r} was accepted')
                try:
                    p.main([str(src), *extra, '--min-time', bad])
                except (SystemExit, ValueError):
                    pass
                else:
                    raise AssertionError(f'--min-time {bad!r} was accepted on stdout')
            assert stdout.getvalue() == '' and not out.exists(), (bad, stdout.getvalue())

    # Input errors keep their published type and prefix, with or without the new options.
    broken = td / 'broken.json'
    broken.write_text('{', encoding='utf-8')
    for path in (broken, td / 'absent.json'):
        for extra in ([], ['--file', 'lib.py', '--min-time', '1']):
            try:
                p.main([str(path), '--summary', *extra])
            except ValueError as exc:
                assert str(exc).startswith('cannot load report'), exc
            else:
                raise AssertionError('expected ValueError')
print('future-5 ok')
PY
