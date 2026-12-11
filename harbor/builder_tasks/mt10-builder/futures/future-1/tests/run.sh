#!/usr/bin/env bash
set -euo pipefail
PYTHON="${PYTHON:-python3}"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
"$PYTHON" - <<'PY'
import copy
import json
import tempfile
from pathlib import Path


def expect_value_error(fn, label):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError(f'{label}: expected ValueError')


def frame(function, file, line, time):
    return {'function': function, 'file': file, 'line': line, 'time': time}


def frames():
    return [frame('a', 'x.py', 1, 2), frame('b', 'y.py', 2, 3), frame('a', 'y.txt', 3, 1)]


def meta():
    return {'host': 'h1', 'tags': ['x', 'y'], 'nested': {'k': [1, 2], 'z': None}}


# ---- make_report ---------------------------------------------------------
import profilerpt as p

source_meta = meta()
report = p.make_report(frames(), meta=source_meta)
assert report['frames'] == frames(), report
assert report['meta'] == meta(), report
assert report['meta'] is not source_meta
assert report['meta']['tags'] is not source_meta['tags']
assert report['meta']['nested'] is not source_meta['nested']
source_meta['tags'].append('later')
source_meta['nested']['k'].append(99)
assert report['meta'] == meta(), 'make_report must deep-copy meta'

plain = p.make_report(frames())
assert 'meta' not in plain and plain['frames'] == frames(), plain
assert p.make_report(frames(), meta=None) == plain
assert p.make_report(frames(), meta={})['meta'] == {}
assert p.make_report([], meta=meta())['frames'] == []
for bad in (['a'], 'x', 3, 1.5, True, ('k', 'v')):
    expect_value_error(lambda bad=bad: p.make_report(frames(), meta=bad), f'make_report meta={bad!r}')

# ---- validate_report -------------------------------------------------------
p.validate_report({'frames': frames(), 'meta': meta()})
p.validate_report({'frames': frames(), 'meta': {}})
p.validate_report({'frames': frames()})
for bad in (['a'], 'x', 3, None, True):
    expect_value_error(lambda bad=bad: p.validate_report({'frames': frames(), 'meta': bad}),
                       f'validate_report meta={bad!r}')
# Published behavior at the same call site is unchanged.
expect_value_error(lambda: p.validate_report({'frames': [{'function': 'a'}], 'meta': meta()}), 'missing fields')
expect_value_error(lambda: p.validate_report({'frames': [frame('', 'x', 1, 1)], 'meta': meta()}), 'empty function')
expect_value_error(lambda: p.validate_report({'frames': [frame('a', 'x', 1, -1)], 'meta': meta()}), 'negative time')

# ---- derived reports: filter_* and order_frames ------------------------------
operations = {
    'filter_function': (lambda r: p.filter_function(r, 'a'),
                        [frame('a', 'x.py', 1, 2), frame('a', 'y.txt', 3, 1)]),
    'filter_file': (lambda r: p.filter_file(r, '.py'),
                    [frame('a', 'x.py', 1, 2), frame('b', 'y.py', 2, 3)]),
    'filter_min_time': (lambda r: p.filter_min_time(r, 2),
                        [frame('a', 'x.py', 1, 2), frame('b', 'y.py', 2, 3)]),
    'order_frames': (lambda r: p.order_frames(r),
                     [frame('b', 'y.py', 2, 3), frame('a', 'x.py', 1, 2), frame('a', 'y.txt', 3, 1)]),
}
for name, (operation, expected_frames) in operations.items():
    source = p.make_report(frames(), meta=meta())
    snapshot = copy.deepcopy(source)
    result = operation(source)
    assert result is not source, name
    assert result['frames'] == expected_frames, (name, result)
    assert result['meta'] == meta(), (name, result)
    assert result['meta'] is not source['meta'], name
    assert result['meta']['tags'] is not source['meta']['tags'], name
    assert result['meta']['nested']['k'] is not source['meta']['nested']['k'], name
    assert source == snapshot, f'{name} mutated its input'
    result['meta']['tags'].append('changed')
    result['meta']['nested']['k'].append(7)
    result['meta']['host'] = 'other'
    assert source['meta'] == meta(), f'{name}: result meta aliases the source meta'

    # Without meta the derived report has no meta key (nothing new appears).
    bare = p.make_report(frames())
    bare_result = operation(bare)
    assert 'meta' not in bare_result, (name, bare_result)
    assert bare_result['frames'] == expected_frames, (name, bare_result)

    # An empty meta mapping is still carried through.
    empty_meta = operation(p.make_report(frames(), meta={}))
    assert empty_meta['meta'] == {}, (name, empty_meta)

# ---- reports that do not use meta are unaffected by it -----------------------
with_meta = p.make_report(frames(), meta=meta())
without_meta = p.make_report(frames())
assert p.function_summary(with_meta) == p.function_summary(without_meta) == [('a', 3), ('b', 3)]
assert p.function_summary(with_meta, limit=1) == [('a', 3)]
assert p.summarize(with_meta)['function_times'] == {'a': 3, 'b': 3}
assert p.summarize(with_meta)['frame_count'] == 3
assert p.summarize(with_meta)['total_time'] == 6
assert p.render_text(with_meta) == p.render_text(without_meta)
assert p.render_speedscope(with_meta) == p.render_speedscope(without_meta)
assert p.report_duration(with_meta) == 6

# ---- render_json / render / write_report / load_report round trip -------------
for text in (p.render_json(with_meta), p.render(with_meta, 'json'),
             p.render_json(with_meta, indent=2, sort_keys=False),
             p.render_json(with_meta, indent=4, sort_keys=True)):
    document = json.loads(text)
    assert document['meta'] == meta(), document
    assert document['frames'] == frames(), document
for text in (p.render_json(without_meta), p.render(without_meta, 'json')):
    document = json.loads(text)
    assert 'meta' not in document, document
    assert document['frames'] == frames(), document
# Default serialization is unchanged for a report without meta.
assert json.loads(p.render_json(p.make_report([])))['frames'] == []

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    written = p.write_report(td / 'nested' / 'with.json', with_meta, 'json')
    loaded = p.load_report(written)
    assert loaded['meta'] == meta(), loaded
    assert loaded['frames'] == frames(), loaded
    # The loaded report flows through the same pipeline again.
    again = p.filter_function(loaded, 'b')
    assert again['meta'] == meta() and again['frames'] == [frame('b', 'y.py', 2, 3)]
    assert p.load_report(p.write_report(td / 'again.json', again, 'json'))['meta'] == meta()

    p.write_report(td / 'without.json', without_meta, 'json')
    assert 'meta' not in p.load_report(td / 'without.json')

    def raw(name, document):
        path = td / name
        path.write_text(json.dumps(document), encoding='utf-8')
        return path

    assert p.load_report(raw('ok.json', {'frames': frames(), 'meta': {'k': 'v'}}))['meta'] == {'k': 'v'}
    assert p.load_report(raw('empty-meta.json', {'frames': [], 'meta': {}}))['meta'] == {}
    for bad in (['a'], 'x', 3, None, True):
        path = raw('bad.json', {'frames': frames(), 'meta': bad})
        expect_value_error(lambda path=path: p.load_report(path), f'load_report meta={bad!r}')
    # Published load errors are unchanged.
    broken = td / 'broken.json'
    broken.write_text('{', encoding='utf-8')
    try:
        p.load_report(broken)
    except ValueError as exc:
        assert str(exc).startswith('cannot load report'), exc
    else:
        raise AssertionError('invalid JSON must raise ValueError')
print('future-1 ok')
PY
