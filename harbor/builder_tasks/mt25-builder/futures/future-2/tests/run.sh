#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" - <<'PY'
import hashlib
import json
import re
import tempfile
from pathlib import Path

HEX = re.compile(r'^[0-9a-f]{64}$')


def sha(data):
    return hashlib.sha256(data).hexdigest()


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


def oracle(files):
    """Unreferenced candidates computed independently from the published layout."""
    referenced = set()
    for key, data in files.items():
        if key.startswith('.track/stages/') or key.startswith('.track/snapshots/'):
            referenced.add(json.loads(data)['digest'])
    return sorted('.track/cache/' + key.rsplit('/', 1)[1] for key in files
                  if key.startswith('.track/cache/') and key.count('/') == 2
                  and HEX.match(key.rsplit('/', 1)[1]) and key.rsplit('/', 1)[1] not in referenced)


def record_file(files, folder, name):
    found = [key for key, data in files.items()
             if key.startswith(folder) and json.loads(data).get('path') == name]
    assert len(found) == 1, (folder, name, found)
    return found[0]


with tempfile.TemporaryDirectory() as temporary:
    from localtrack import Tracker
    root = Path(temporary)
    tracker = Tracker(root)
    assert tracker.prune_cache() == [] and tracker.prune_cache(preview=True) == []
    assert tree(root) == {} and not (root / '.track').exists()

    put(root, 'a.txt', b'a1')
    put(root, 'sub/c.txt', b'c1')
    tracker.add(['a.txt', 'sub/c.txt'])
    put(root, 'a.txt', b'a2')
    put(root, 'sub/c.txt', b'c2')
    tracker.add(['a.txt', 'sub/c.txt'])
    put(root, 'b.txt', b'a2')                      # shares a.txt's current object
    tracker.add(['b.txt'])
    assert tracker.rollback(['sub/c.txt']) == ['sub/c.txt']   # c2's object loses its owner
    planted = [b'orphan-one', b'orphan-two']
    for data in planted:
        put(root, '.track/cache/' + sha(data), data)
    put(root, '.track/cache/notes.txt', b'not a cache object')
    put(root, '.track/cache/' + sha(b'upper').upper(), b'upper')
    before = tree(root)
    expected = oracle(before)
    for data in planted:
        assert '.track/cache/' + sha(data) in expected
    assert '.track/cache/' + sha(b'a1') not in expected      # kept alive by a snapshot
    assert '.track/cache/' + sha(b'a2') not in expected      # shared by two stages

    # Preview, then apply, then idempotence.
    for bad in (1, 0, 'yes', None):
        expect(ValueError, tracker.prune_cache, preview=bad)
        assert tree(root) == before, bad
    assert tracker.prune_cache(preview=True) == expected
    assert tree(root) == before
    assert tracker.prune_cache() == expected
    after = tree(root)
    assert after == {k: v for k, v in before.items() if '.track/cache/' + k.split('/')[-1] not in expected
                     or not k.startswith('.track/cache/')}, sorted(set(before) ^ set(after))
    assert oracle(after) == []
    assert tracker.prune_cache() == [] and tracker.prune_cache(preview=True) == []
    assert tree(root) == after

    # The repository still works: status, rollback (snapshot object kept), re-adding pruned content.
    states = {r['path']: r for r in tracker.status()}
    assert sorted(states) == ['a.txt', 'b.txt', 'sub/c.txt']
    for record in states.values():
        assert record['status'] == 'clean' and not record.get('cache_missing'), record
    assert tracker.rollback(['a.txt']) == ['a.txt']
    assert (root / 'a.txt').read_bytes() == b'a1'
    assert all(not r.get('cache_missing') for r in tracker.status())
    put(root, 'again.txt', planted[0])
    assert tracker.add(['again.txt'])[0]['digest'] == sha(planted[0])
    assert (root / '.track/cache' / sha(planted[0])).read_bytes() == planted[0]
    assert tracker.prune_cache() == oracle(tree(root)) == []
    assert {r['path']: r['status'] for r in tracker.status()} == {
        'a.txt': 'clean', 'again.txt': 'clean', 'b.txt': 'clean', 'sub/c.txt': 'clean'}

with tempfile.TemporaryDirectory() as temporary:
    from localtrack import Tracker
    root = Path(temporary)
    tracker = Tracker(root)
    put(root, 'a.txt', b'a1')
    put(root, 'b.txt', b'b1')
    tracker.add(['a.txt', 'b.txt'])
    put(root, 'a.txt', b'a2')
    tracker.add(['a.txt'])
    put(root, '.track/cache/' + sha(b'orphan'), b'orphan')
    clean = tree(root)
    stage_b = record_file(clean, '.track/stages/', 'b.txt')
    snapshot_a = record_file(clean, '.track/snapshots/', 'a.txt')
    assert oracle(clean) == ['.track/cache/' + sha(b'orphan')]

    # Unreadable metadata: nothing may be removed, preview included.
    for key, broken in ((snapshot_a, b'{not json'), (snapshot_a, b'{"version":1,"path":"a.txt"}'),
                        (stage_b, b'[]'), (stage_b, b'{"version":1,"path":"b.txt","digest":5}')):
        (root / key).write_bytes(broken)
        damaged = tree(root)
        expect(ValueError, tracker.prune_cache)
        expect(ValueError, tracker.prune_cache, preview=True)
        assert tree(root) == damaged, key
        (root / key).write_bytes(clean[key])
    assert tree(root) == clean
    assert tracker.prune_cache(preview=True) == ['.track/cache/' + sha(b'orphan')]
    assert tracker.prune_cache() == ['.track/cache/' + sha(b'orphan')]
    assert tracker.rollback(['a.txt']) == ['a.txt'] and (root / 'a.txt').read_bytes() == b'a1'

print('ok')
PY
