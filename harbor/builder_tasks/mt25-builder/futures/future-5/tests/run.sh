#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" - <<'PY'
import json
import tempfile
from pathlib import Path


def tree(root):
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob('*')) if path.is_file()}


def put(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def expect(kinds, function, *args, **options):
    try:
        function(*args, **options)
    except kinds as error:
        return error
    except Exception as error:
        raise AssertionError('wrong exception %r for %r' % (error, options))
    raise AssertionError('expected %r for %r' % (kinds, options))


def make(root):
    from localtrack import Tracker
    tracker = Tracker(root)
    put(root, 'b-tracked.txt', b'dup')
    put(root, 'e-edited.txt', b'old')
    tracker.add(['b-tracked.txt', 'e-edited.txt'])
    put(root, 'e-edited.txt', b'newer bytes')             # tracked, now changed
    put(root, 'a-new.txt', b'a')
    put(root, 'c-new.txt', b'dup')                         # same bytes as b-tracked: still new
    put(root, 'd-new.txt', b'd')
    put(root, 'sub/p.txt', b'p')
    put(root, 'sub/q.txt', b'q')
    put(root, 'sub/r.txt', b'r')
    put(root, 'list.txt', b'a-new.txt\nc-new.txt\nd-new.txt\nb-tracked.txt\n')
    return tracker


ALL = ['a-new.txt', 'b-tracked.txt', 'c-new.txt', 'd-new.txt', 'e-edited.txt']
with tempfile.TemporaryDirectory() as temporary:
    import localtrack
    root = Path(temporary)
    tracker = make(root)
    before = tree(root)
    SELECT = localtrack.SelectionError

    # Table over preview: (targets, options, expected names, or SelectionError)
    table = [
        (ALL, {}, ALL),
        (ALL, {'max_new_stages': None}, ALL),
        (ALL, {'max_new_stages': 3}, ALL),
        (ALL, {'max_new_stages': 100}, ALL),
        (ALL, {'max_new_stages': 2}, SELECT),
        (ALL, {'max_new_stages': 0}, SELECT),
        (ALL, {'max_new_stages': 2, 'target_limit': 3}, ALL[:3]),
        (ALL, {'max_new_stages': 1, 'target_limit': 3}, SELECT),
        (ALL, {'max_new_stages': 2, 'target_offset': 1}, ALL[1:]),
        (ALL, {'max_new_stages': 1, 'target_offset': 1}, SELECT),
        (ALL, {'max_new_stages': 1, 'exclude': ['c-new.txt', 'd-new.txt']}, ['a-new.txt', 'b-tracked.txt', 'e-edited.txt']),
        (ALL, {'max_new_stages': 0, 'include': ['b-*', 'e-*']}, ['b-tracked.txt', 'e-edited.txt']),
        (ALL, {'max_new_stages': 0, 'suffixes': ['.md']}, []),
        (['b-tracked.txt', 'e-edited.txt'], {'max_new_stages': 0}, ['b-tracked.txt', 'e-edited.txt']),
        (['c-new.txt'], {'max_new_stages': 0}, SELECT),
        (['c-new.txt'], {'max_new_stages': 1}, ['c-new.txt']),
        (['sub'], {'max_new_stages': 3}, ['sub/p.txt', 'sub/q.txt', 'sub/r.txt']),
        (['sub'], {'max_new_stages': 2}, SELECT),
        (['sub', 'b-tracked.txt'], {'max_new_stages': 2}, SELECT),
        ([], {'max_new_stages': 2, 'manifest': 'list.txt'}, SELECT),
        ([], {'max_new_stages': 3, 'manifest': 'list.txt'}, ['a-new.txt', 'b-tracked.txt', 'c-new.txt', 'd-new.txt']),
        (['sub'], {'max_new_stages': 0, 'directories_only': True}, ['sub']),
        (['sub'], {'max_new_stages': 0, 'files_only': True}, []),
        (['sub/p.txt', 'sub/p.txt'], {'max_new_stages': 1}, ['sub/p.txt']),
        (ALL, {'max_new_stages': 0, 'target_limit': 0}, []),
    ]
    for targets, options, expected in table:
        variants = ({},) if 'directories_only' in options else ({}, {'preview_details': True}, {'preview_hashes': True})
        for variant in variants:
            call = dict(options, **variant)
            if expected is SELECT:
                expect(SELECT, tracker.add, targets, preview=True, sort_targets=True, **call)
                expect(SELECT, tracker.add, targets, sort_targets=True, **call)
            else:
                result = tracker.add(targets, preview=True, sort_targets=True, **call)
                if variant:
                    result = [entry['path'] for entry in result]
                assert result == expected, (targets, call, result)
            assert tree(root) == before, (targets, call)

    # Reports are only written when the budget holds.
    for options in ({'preview': True}, {}):
        expect(SELECT, tracker.add, ALL, max_new_stages=2, selection_manifest='out/s.json',
               summary_manifest='out/m.json', **options)
        assert tree(root) == before and not (root / 'out').exists(), options
    assert tracker.add(ALL, preview=True, sort_targets=True, max_new_stages=3,
                       selection_manifest='out/s.json', summary_manifest='out/m.json') == ALL
    assert json.loads((root / 'out/s.json').read_text(encoding='utf-8'))['targets'] == ALL
    assert json.loads((root / 'out/m.json').read_text(encoding='utf-8'))['count'] == 5
    (root / 'out/s.json').unlink()
    (root / 'out/m.json').unlink()
    assert tree(root) == before

    # Invalid values are rejected before side effects, whatever would be selected.
    for bad in (True, False, -1, 1.5, '2', [1]):
        for targets in (ALL, [], ['sub']):
            expect(ValueError, tracker.add, targets, max_new_stages=bad)
            expect(ValueError, tracker.add, targets, preview=True, max_new_stages=bad,
                   selection_manifest='out/never.json')
        assert tree(root) == before, bad

    # Real adds: all-or-nothing, including updates of tracked files in the same call.
    expect(SELECT, tracker.add, ALL, max_new_stages=2)
    assert tree(root) == before and not (root / '.track/snapshots/e-edited.txt.json').exists()
    records = tracker.add(ALL, max_new_stages=3, sort_targets=True)
    assert [r['path'] for r in records] == ALL
    after = tree(root)
    assert json.loads(after['.track/snapshots/e-edited.txt.json'])['path'] == 'e-edited.txt'
    assert {r['path']: r['status'] for r in tracker.status()} == {name: 'clean' for name in ALL}

    # Everything tracked now: a zero budget admits unchanged and changed tracked files.
    assert [r['path'] for r in tracker.add(ALL, max_new_stages=0, sort_targets=True)] == ALL
    assert tree(root) == after
    put(root, 'b-tracked.txt', b'dup changed')
    put(root, 'e-edited.txt', b'third')
    assert [r['path'] for r in tracker.add(['b-tracked.txt', 'e-edited.txt'], max_new_stages=0)] == [
        'b-tracked.txt', 'e-edited.txt']
    put(root, 'f-new.txt', b'f')
    expect(SELECT, tracker.add, ['f-new.txt', 'b-tracked.txt'], max_new_stages=0)
    put(root, 'b-tracked.txt', b'dup changed twice')
    snapshots = {k: v for k, v in tree(root).items() if k.startswith('.track/snapshots/')}
    expect(SELECT, tracker.add, ['b-tracked.txt', 'f-new.txt'], max_new_stages=0)
    assert {k: v for k, v in tree(root).items() if k.startswith('.track/snapshots/')} == snapshots
    assert [r['path'] for r in tracker.add(['b-tracked.txt', 'f-new.txt'], max_new_stages=1)] == [
        'b-tracked.txt', 'f-new.txt']

print('ok')
PY
