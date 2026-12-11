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

NAN = float('nan')
INF = float('inf')
BAD_TIMES = [True, False, NAN, INF, -INF, -1, -0.5, '1', None, [1]]


def frame(function, time):
    return {'function': function, 'file': 'app.py', 'line': 1, 'time': time}


def bad_reports():
    for bad in BAD_TIMES:
        yield repr(bad), {'frames': [frame('a', 1), frame('b', bad)]}
        yield repr(bad), {'frames': [frame('a', bad), frame('b', 2)]}


def expect_value_error(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f'{label}: expected ValueError')


with tempfile.TemporaryDirectory() as td:
    td = Path(td)

    # Entry points that take a report object.
    report_ops = {
        'validate_report': lambda r: p.validate_report(r),
        'report_duration': lambda r: p.report_duration(r),
        'summarize': lambda r: p.summarize(r),
        'function_summary': lambda r: p.function_summary(r),
        'function_summary(limit)': lambda r: p.function_summary(r, limit=1),
        'filter_min_time': lambda r: p.filter_min_time(r, 0),
        'order_frames': lambda r: p.order_frames(r),
        'render_text': lambda r: p.render_text(r),
        'render_speedscope': lambda r: p.render_speedscope(r),
        'render(text)': lambda r: p.render(r, 'text'),
        'render(speedscope)': lambda r: p.render(r, 'speedscope'),
    }
    for label, report in bad_reports():
        for name, op in report_ops.items():
            expect_value_error(lambda op=op, report=report: op(report), f'{name} time={label}')

    # write_report: invalid time is rejected before the destination is touched.
    counter = 0
    for label, report in bad_reports():
        for fmt in ('text', 'speedscope'):
            counter += 1
            missing = td / f'new-{counter}' / 'out.txt'
            expect_value_error(lambda: p.write_report(missing, report, fmt), f'write_report {fmt} time={label}')
            assert not missing.exists(), f'write_report created {missing} for time={label}'
            existing = td / f'old-{counter}.txt'
            existing.write_bytes(b'KEEP')
            expect_value_error(lambda: p.write_report(existing, report, fmt), f'write_report overwrite {fmt} time={label}')
            assert existing.read_bytes() == b'KEEP', 'write_report modified an existing file'

    # load_report / main: invalid times spelled in a JSON file.
    raw_documents = [
        '{"frames": [{"function": "a", "file": "app.py", "line": 1, "time": 1}, '
        '{"function": "b", "file": "app.py", "line": 2, "time": %s}]}' % token
        for token in ('NaN', 'Infinity', '-Infinity', 'true', 'false', 'null', '"1"', '-1', '[1]')
    ]
    for index, text in enumerate(raw_documents):
        src = td / f'bad-{index}.json'
        src.write_text(text, encoding='utf-8')
        expect_value_error(lambda src=src: p.load_report(src), f'load_report {text[-12:]}')
        for argv_extra in ([], ['--summary']):
            out = td / f'main-out-{index}-{len(argv_extra)}.txt'
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                expect_value_error(lambda src=src: p.main([str(src), *argv_extra]), f'main stdout {text[-12:]}')
                expect_value_error(lambda src=src, out=out: p.main([str(src), *argv_extra, '-o', str(out)]),
                                   f'main -o {text[-12:]}')
            assert buffer.getvalue() == '', f'main printed output for invalid input: {buffer.getvalue()!r}'
            assert not out.exists(), 'main created the output file for invalid input'

    # Valid times (including zero, ints, floats) keep the published results.
    good = {'frames': [frame('a', 2), frame('b', 1.5), frame('a', 0.5), frame('z', 0), frame('y', 0.0)]}
    snapshot = json.loads(json.dumps(good))
    assert p.report_duration(good) == 4.0
    assert p.function_summary(good) == [('a', 2.5), ('b', 1.5), ('y', 0), ('z', 0)]
    assert p.function_summary(good, limit=2) == [('a', 2.5), ('b', 1.5)]
    assert p.function_summary(good, limit=0) == []
    summary = p.summarize(good)
    assert summary['frame_count'] == 5 and summary['total_time'] == 4.0, summary
    assert summary['function_times'] == {'a': 2.5, 'b': 1.5, 'z': 0, 'y': 0.0}, summary
    assert [f['time'] for f in p.order_frames(good)['frames']] == [2, 1.5, 0.5, 0, 0.0]
    assert [f['time'] for f in p.filter_min_time(good, 1)['frames']] == [2, 1.5]
    assert [f['time'] for f in p.filter_min_time(good, 0)['frames']] == [2, 1.5, 0.5, 0, 0.0]
    text = p.render_text(good)
    assert 'a' in text and 'b' in text, text
    assert 'a' in p.render(good, 'text')
    document = json.loads(p.render_speedscope(good))
    assert p.validate_speedscope(document) is document
    assert document['profiles'][0]['weights'] == [2, 1.5, 0.5, 0, 0.0], document
    p.validate_report(good)
    assert good == snapshot, 'valid operations mutated the report'

    # Invalid limit is still ValueError on a valid report (published behavior).
    for bad_limit in (-1, True, 1.5, '1'):
        expect_value_error(lambda bad_limit=bad_limit: p.function_summary(good, limit=bad_limit), f'limit={bad_limit!r}')
    expect_value_error(lambda: p.render(good, 'xml'), 'unknown format')

    # write_report/load_report/main work for valid reports.
    for fmt, suffix in (('text', 'txt'), ('speedscope', 'json')):
        path = td / 'ok' / f'out.{suffix}'
        written = p.write_report(path, good, fmt)
        assert Path(written) == path and path.read_text(encoding='utf-8') == p.render(good, fmt)
    json_path = td / 'good.json'
    json_path.write_text(json.dumps(good), encoding='utf-8')
    assert p.load_report(json_path) == good
    for argv_extra in ([], ['--format', 'json']):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            assert p.main([str(json_path), *argv_extra, '--summary']) == 0
        lines = [line.strip().split(': ') for line in buffer.getvalue().splitlines() if line.strip()]
        assert [(name, float(value)) for name, value in lines] == [('a', 2.5), ('b', 1.5), ('y', 0.0), ('z', 0.0)], lines
    empty = {'frames': []}
    assert p.report_duration(empty) == 0 and p.function_summary(empty) == []
    p.validate_report(empty)
print('future-2 ok')
PY
