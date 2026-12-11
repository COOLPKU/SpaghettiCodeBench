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
from contextlib import redirect_stdout
from pathlib import Path

import profilerpt as p


def frame(function, file, line, time):
    return {'function': function, 'file': file, 'line': line, 'time': time}


FRAMES = [
    frame('Main', 'a.py', 1, 1),
    frame('main', 'a.py', 2, 2),
    frame('Work', 'b.py', 3, 3),
    frame('MAIN', 'a.py', 4, 1),
    frame('Stra\u00dfe', 's.py', 5, 1),
    frame('STRASSE', 's.py', 6, 1),
]
REPORT = {'frames': FRAMES}
EXACT = [('Work', 3), ('main', 2), ('MAIN', 1), ('Main', 1), ('STRASSE', 1), ('Stra\u00dfe', 1)]
FOLDED = [('main', 4), ('work', 3), ('strasse', 2)]


def expect_value_error(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f'{label}: expected ValueError')


# ---- function_summary -----------------------------------------------------------
snapshot = copy.deepcopy(REPORT)
assert p.function_summary(REPORT) == EXACT
assert p.function_summary(REPORT, ignore_case=False) == EXACT
assert p.function_summary(REPORT, ignore_case=True) == FOLDED
assert p.function_summary(REPORT, limit=2, ignore_case=True) == FOLDED[:2]
assert p.function_summary(REPORT, 1, ignore_case=True) == FOLDED[:1]
assert p.function_summary(REPORT, limit=0, ignore_case=True) == []
assert p.function_summary(REPORT, limit=10, ignore_case=True) == FOLDED
assert p.function_summary(REPORT, limit=2) == EXACT[:2]
assert p.function_summary({'frames': []}, ignore_case=True) == []
for bad_limit in (-1, True, 1.5, '1'):
    expect_value_error(lambda bad_limit=bad_limit: p.function_summary(REPORT, limit=bad_limit, ignore_case=True),
                       f'function_summary limit={bad_limit!r}')
    expect_value_error(lambda bad_limit=bad_limit: p.function_summary(REPORT, limit=bad_limit),
                       f'function_summary default limit={bad_limit!r}')

# ---- summarize --------------------------------------------------------------------
default_summary = p.summarize(REPORT)
assert default_summary['function_times'] == {'Work': 3, 'main': 2, 'MAIN': 1, 'Main': 1, 'STRASSE': 1, 'Stra\u00dfe': 1}
assert default_summary['frame_count'] == 6 and default_summary['total_time'] == 9
folded_summary = p.summarize(REPORT, ignore_case=True)
assert folded_summary['function_times'] == {'main': 4, 'work': 3, 'strasse': 2}, folded_summary
assert folded_summary['frame_count'] == 6 and folded_summary['total_time'] == 9, folded_summary
assert p.summarize(REPORT, ignore_case=False)['function_times'] == default_summary['function_times']
assert p.summarize({'frames': []}, ignore_case=True)['function_times'] == {}

# ---- filter_function ----------------------------------------------------------------
exact = p.filter_function(REPORT, 'main')
assert exact['frames'] == [FRAMES[1]], exact
assert p.filter_function(REPORT, 'main', ignore_case=False)['frames'] == [FRAMES[1]]
assert p.filter_function(REPORT, 'MAIN')['frames'] == [FRAMES[3]]
for name in ('main', 'MAIN', 'Main', 'mAiN'):
    folded = p.filter_function(REPORT, name, ignore_case=True)
    assert folded['frames'] == [FRAMES[0], FRAMES[1], FRAMES[3]], (name, folded)
    assert folded is not REPORT
for name in ('strasse', 'STRASSE', 'Stra\u00dfe', 'stra\u00dfe'):
    assert p.filter_function(REPORT, name, ignore_case=True)['frames'] == [FRAMES[4], FRAMES[5]], name
assert p.filter_function(REPORT, 'absent', ignore_case=True)['frames'] == []
assert p.filter_function(REPORT, 'work', ignore_case=True)['frames'] == [FRAMES[2]]
assert p.filter_function(REPORT, 'work')['frames'] == []

# ---- ignore_case must be a bool for every operation ---------------------------------
for bad in (0, 1, 'yes', None, [True]):
    expect_value_error(lambda bad=bad: p.summarize(REPORT, ignore_case=bad), f'summarize ignore_case={bad!r}')
    expect_value_error(lambda bad=bad: p.function_summary(REPORT, ignore_case=bad),
                       f'function_summary ignore_case={bad!r}')
    expect_value_error(lambda bad=bad: p.filter_function(REPORT, 'main', ignore_case=bad),
                       f'filter_function ignore_case={bad!r}')
assert REPORT == snapshot, 'an operation mutated the report'

# ---- CLI --------------------------------------------------------------------------------
parser = p.build_parser()
assert parser.parse_args(['in.json']).ignore_case is False
assert parser.parse_args(['in.json', '--ignore-case']).ignore_case is True

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    src = td / 'in.json'
    src.write_text(json.dumps(REPORT), encoding='utf-8')

    def cli(*argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            assert p.main([str(src), *argv]) == 0
        return [line.strip() for line in buffer.getvalue().splitlines() if line.strip()]

    def as_lines(rows):
        return [f'{name}: {time}' for name, time in rows]

    table = [
        (['--summary'], as_lines(EXACT)),
        (['--summary', '--ignore-case'], as_lines(FOLDED)),
        (['--summary', '--top', '2'], as_lines(EXACT[:2])),
        (['--summary', '--ignore-case', '--top', '1'], as_lines(FOLDED[:1])),
        (['--summary', '--ignore-case', '--top', '2'], as_lines(FOLDED[:2])),
        (['--summary', '--ignore-case', '--top', '0'], []),
        (['--summary', '--function', 'MAIN'], ['MAIN: 1']),
        (['--summary', '--function', 'main'], ['main: 2']),
        (['--summary', '--ignore-case', '--function', 'MAIN'], ['main: 4']),
        (['--summary', '--ignore-case', '--function', 'work'], ['work: 3']),
        (['--summary', '--ignore-case', '--function', 'stra\u00dfe'], ['strasse: 2']),
        (['--summary', '--ignore-case', '--function', 'MAIN', '--top', '1'], ['main: 4']),
        (['--summary', '--ignore-case', '--function', 'absent'], []),
        (['--ignore-case', '--summary', '--function', 'Main'], ['main: 4']),
    ]
    for argv, expected in table:
        assert cli(*argv) == expected, (argv, cli(*argv), expected)

    # File output carries the same text as stdout.
    for argv, expected in table[:5]:
        out = td / 'nested-free-out.txt'
        if out.exists():
            out.unlink()
        assert p.main([str(src), *argv, '-o', str(out)]) == 0
        written = [line.strip() for line in out.read_text(encoding='utf-8').splitlines() if line.strip()]
        assert written == expected, (argv, written, expected)

    # Frame rendering (no --summary) honors the same selection.
    folded_text = '\n'.join(cli('--ignore-case', '--function', 'MAIN')).lower()
    assert 'main' in folded_text and 'work' not in folded_text and 'stra' not in folded_text, folded_text
    exact_text = '\n'.join(cli('--function', 'MAIN'))
    assert 'MAIN' in exact_text and 'Main' not in exact_text and 'main' not in exact_text, exact_text
    json_text = '\n'.join(cli('--format', 'json', '--ignore-case', '--function', 'work')).lower()
    assert 'work' in json_text and 'main' not in json_text and 'strasse' not in json_text, json_text
print('future-3 ok')
PY
