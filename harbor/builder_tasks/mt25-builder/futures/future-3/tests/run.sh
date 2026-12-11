#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" - <<'PY'
import os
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


def pairs(records):
    return [(r['path'], r['status']) for r in records]


with tempfile.TemporaryDirectory() as temporary:
    from localtrack import Tracker
    root = Path(temporary)
    tracker = Tracker(root)
    put(root, 'top.txt', b'top')
    put(root, 'lonely.txt', b'lonely')
    put(root, 'data/b.txt', b'b')
    put(root, 'data/deep/c.txt', b'c')
    put(root, 'data/.hid', b'hidden')
    put(root, 'other/d.txt', b'd')
    assert tracker.status() == [] and tracker.status(include_untracked=False) == []
    fresh = tracker.status(include_untracked=True)
    assert pairs(fresh) == [
        ('data/.hid', 'untracked'), ('data/b.txt', 'untracked'), ('data/deep/c.txt', 'untracked'),
        ('lonely.txt', 'untracked'), ('other/d.txt', 'untracked'), ('top.txt', 'untracked')], fresh
    assert not (root / '.track').exists()          # read-only, even without any state

    put(root, 'data/a.txt', b'a')
    put(root, 'gone.txt', b'gone')
    tracker.add(['top.txt', 'data/a.txt', 'gone.txt'])
    (root / 'gone.txt').unlink()
    put(root, 'top.txt', b'top changed')
    before = tree(root)

    U = 'untracked'
    table = [
        (None, [('data/.hid', U), ('data/a.txt', 'clean'), ('data/b.txt', U),
                ('data/deep/c.txt', U), ('gone.txt', 'missing'), ('lonely.txt', U),
                ('other/d.txt', U), ('top.txt', 'changed')]),
        (['data'], [('data/.hid', U), ('data/a.txt', 'clean'), ('data/b.txt', U),
                    ('data/deep/c.txt', U)]),
        (['data', 'data/b.txt', 'data/deep'], [('data/.hid', U), ('data/a.txt', 'clean'),
                                               ('data/b.txt', U), ('data/deep/c.txt', U)]),
        (['data/deep'], [('data/deep/c.txt', U)]),
        (['data/b.txt'], [('data/b.txt', U)]),
        (['top.txt', 'data/b.txt'], [('data/b.txt', U), ('top.txt', 'changed')]),
        (['lonely.txt', 'lonely.txt'], [('lonely.txt', U)]),
        (['gone.txt'], [('gone.txt', 'missing')]),
        (['nowhere.txt'], []),
        (['other', 'nowhere.txt'], [('other/d.txt', U)]),
    ]
    for targets, expected in table:
        result = tracker.status(targets, include_untracked=True)
        assert pairs(result) == expected, (targets, pairs(result))
        for record in result:
            if record['status'] == U:
                assert record.get('cache_missing') is not True, record
        # the tracked part is the canonical result, byte for byte as records
        canonical = tracker.status(targets)
        assert [r for r in result if r['status'] != U] == canonical, targets
        assert tracker.status(targets, include_untracked=False) == canonical
        assert tree(root) == before, targets
    assert tracker.status(include_untracked=False) == tracker.status()
    assert pairs(tracker.status()) == [('data/a.txt', 'clean'), ('gone.txt', 'missing'),
                                       ('top.txt', 'changed')]

    # Untracked paths are exactly what add(preview) selects that has no stage.
    staged = {r['path'] for r in tracker.status()}
    for targets in (['data'], ['data/b.txt', 'top.txt'], ['other', 'lonely.txt'],
                    ['data', 'other', 'lonely.txt', 'top.txt']):
        selected = tracker.add(targets, preview=True, sort_targets=True)
        untracked = [r['path'] for r in tracker.status(targets, include_untracked=True)
                     if r['status'] == U]
        assert untracked == [p for p in selected if p not in staged], (targets, untracked, selected)
    assert tree(root) == before

    # Staging moves a file from untracked to tracked.
    tracker.add(['data/b.txt'])
    assert pairs(tracker.status(['data'], include_untracked=True)) == [
        ('data/.hid', U), ('data/a.txt', 'clean'), ('data/b.txt', 'clean'),
        ('data/deep/c.txt', U)]
    tracker.add(['data'])
    assert [s for _, s in pairs(tracker.status(['data'], include_untracked=True))] == ['clean'] * 4
    assert [p for p, s in pairs(tracker.status(include_untracked=True)) if s == U] == [
        'lonely.txt', 'other/d.txt']
    settled = tree(root)
    for bad in (1, 0, 'yes', None, [True]):
        expect(ValueError, tracker.status, include_untracked=bad)
        expect(ValueError, tracker.status, ['data'], include_untracked=bad)
        assert tree(root) == settled, bad

with tempfile.TemporaryDirectory() as temporary:
    from localtrack import PathError, Tracker
    base = Path(temporary)
    root = base / 'repo'
    root.mkdir()
    outside = base / 'outside.txt'
    outside.write_bytes(b'secret')
    put(root, 'data/b.txt', b'b')
    tracker = Tracker(root)
    tracker.add(['data/b.txt'])
    os.symlink(outside, root / 'escape.txt')
    before = tree(root)
    for targets in (['../outside.txt'], [str(outside)], ['escape.txt'],
                    ['data/b.txt', '../outside.txt'], ['data', 'escape.txt']):
        expect(PathError, tracker.status, targets, include_untracked=True)
        assert tree(root) == before, targets
    assert [r['path'] for r in tracker.status(['data/b.txt'], include_untracked=True)] == ['data/b.txt']

print('ok')
PY
