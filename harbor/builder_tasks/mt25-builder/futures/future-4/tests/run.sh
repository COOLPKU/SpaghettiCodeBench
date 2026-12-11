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
        raise AssertionError('wrong exception %r for %r %r' % (error, args, options))
    raise AssertionError('expected %r for %r %r' % (kinds, args, options))


def records(files, folder):
    return {json.loads(data)['path']: key for key, data in files.items()
            if key.startswith(folder)}


def build(root):
    """Tracked: data/x, data/y, data2/z, shared.txt (ends up sharing data/y's object), solo.txt."""
    from localtrack import Tracker
    tracker = Tracker(root)
    put(root, 'data/x', b'x1')
    put(root, 'data/y', b'shared bytes')
    put(root, 'data2/z', b'z1')
    put(root, 'shared.txt', b'shared0')
    put(root, 'solo.txt', b's1')
    tracker.add(['data/x', 'data/y', 'data2/z', 'shared.txt', 'solo.txt'])
    for name, content in (('data/x', b'x2'), ('data2/z', b'z2'), ('solo.txt', b's2'),
                          ('shared.txt', b'shared bytes')):    # now shares data/y's object
        put(root, name, content)
    tracker.add(['data/x', 'data2/z', 'solo.txt', 'shared.txt'])   # snapshots for all but data/y
    return tracker


def names(records_):
    return [r['path'] for r in records_]


with tempfile.TemporaryDirectory() as temporary:
    import localtrack
    root = Path(temporary)
    tracker = build(root)
    before = tree(root)
    stages = records(before, '.track/stages/')
    snapshots = records(before, '.track/snapshots/')
    assert sorted(stages) == ['data/x', 'data/y', 'data2/z', 'shared.txt', 'solo.txt']
    assert sorted(snapshots) == ['data/x', 'data2/z', 'shared.txt', 'solo.txt']
    caches = {k: v for k, v in before.items() if k.startswith('.track/cache/')}

    # Preview over several selector shapes changes nothing and matches the real call.
    table = [
        (['data'], ['data/x', 'data/y']),
        (['data/x'], ['data/x']),
        (['data', 'data/y', 'data/x'], ['data/x', 'data/y']),
        (['solo.txt', 'data2'], ['data2/z', 'solo.txt']),
        (['data', 'data2', 'shared.txt', 'solo.txt'],
         ['data/x', 'data/y', 'data2/z', 'shared.txt', 'solo.txt']),
        ([], []),
    ]
    for targets, expected in table:
        assert tracker.untrack(targets, preview=True) == expected, targets
        assert tree(root) == before, targets

    # Error contract: nothing is removed.
    expect(localtrack.MissingTargetError, tracker.untrack, ['nowhere.txt'])
    expect(localtrack.MissingTargetError, tracker.untrack, ['data/x', 'nowhere.txt'])
    expect(localtrack.MissingTargetError, tracker.untrack, ['data/x', 'data3'], preview=True)
    expect(localtrack.MissingTargetError, tracker.untrack, ['dat'])          # not a component boundary
    expect(localtrack.PathError, tracker.untrack, ['../escape'])
    expect(localtrack.PathError, tracker.untrack, ['data/x', '/etc/passwd'])
    for bad in (1, 0, 'yes', None):
        expect(ValueError, tracker.untrack, ['data/x'], preview=bad)
    assert tree(root) == before

    # Real call: stage and snapshot of data/x (and data/y) go, bytes elsewhere stay.
    assert tracker.untrack(['data']) == ['data/x', 'data/y']
    after = tree(root)
    for gone in (stages['data/x'], stages['data/y'], snapshots['data/x']):
        assert gone not in after, gone
    assert {k: v for k, v in before.items() if k not in (
        stages['data/x'], stages['data/y'], snapshots['data/x'])} == after
    assert {k: v for k, v in after.items() if k.startswith('.track/cache/')} == caches
    assert (root / 'data/x').read_bytes() == b'x2' and (root / 'data/y').read_bytes() == b'shared bytes'
    assert [(r['path'], r['status']) for r in tracker.status()] == [
        ('data2/z', 'clean'), ('shared.txt', 'clean'), ('solo.txt', 'clean')]
    # shared.txt still has its cache object although data/y gave up the same bytes
    assert all(not r.get('cache_missing') for r in tracker.status())
    expect(localtrack.MissingTargetError, tracker.untrack, ['data'])
    expect(localtrack.MissingTargetError, tracker.untrack, ['data/x'], preview=True)

    # rollback over the remaining paths restores them but never resurrects data/x.
    assert tracker.rollback() == ['data2/z', 'shared.txt', 'solo.txt']
    assert (root / 'data2/z').read_bytes() == b'z1' and (root / 'solo.txt').read_bytes() == b's1'
    assert (root / 'shared.txt').read_bytes() == b'shared0'
    assert (root / 'data/x').read_bytes() == b'x2'
    assert 'data/x' not in records(tree(root), '.track/stages/')
    assert 'data/x' not in records(tree(root), '.track/snapshots/')

    # Re-adding tracks as new: no snapshot although the bytes differ from the old stage.
    put(root, 'data/x', b'x3')
    assert names(tracker.add(['data/x'])) == ['data/x']
    again = tree(root)
    assert 'data/x' in records(again, '.track/stages/')
    assert 'data/x' not in records(again, '.track/snapshots/')
    assert [r['path'] for r in tracker.status(['data'])] == ['data/x']

    # Tracked but deleted paths can be untracked; a second path stays untouched.
    (root / 'solo.txt').unlink()
    mid = tree(root)
    assert tracker.untrack(['solo.txt'], preview=True) == ['solo.txt']
    assert tree(root) == mid
    assert tracker.untrack(['solo.txt']) == ['solo.txt']
    assert [(r['path'], r['status']) for r in tracker.status()] == [
        ('data/x', 'clean'), ('data2/z', 'clean'), ('shared.txt', 'clean')]

print('ok')
PY
