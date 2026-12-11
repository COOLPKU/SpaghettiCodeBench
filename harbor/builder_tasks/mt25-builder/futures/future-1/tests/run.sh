#!/usr/bin/env bash
set -eu
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
"${PYTHON:-python3}" - <<'PY'
import hashlib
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


def stage_of(files, name):
    found = [data for key, data in files.items()
             if key.startswith('.track/stages/') and json.loads(data).get('path') == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def expect(kinds, function, *args, **options):
    try:
        function(*args, **options)
    except kinds as error:
        return error
    except Exception as error:
        raise AssertionError('wrong exception %r for %r' % (error, options))
    raise AssertionError('expected %r for %r' % (kinds, options))


def make(root):
    """Four tracked files (two end up changed) plus two untracked files."""
    from localtrack import Tracker
    put(root, 'unchanged.txt', b'same')
    put(root, 'data/keep.txt', b'keep')
    put(root, 'data/edit.txt', b'v1')
    put(root, 'tracked-edit.txt', b'old')
    tracker = Tracker(root)
    tracker.add(['unchanged.txt', 'data/keep.txt', 'data/edit.txt', 'tracked-edit.txt'])
    put(root, 'data/edit.txt', b'v2')
    put(root, 'tracked-edit.txt', b'newer')
    put(root, 'unchanged.txt', b'same')      # rewritten with identical bytes
    put(root, 'fresh.txt', b'fresh!')
    put(root, 'data/fresh2.txt', b'f2')
    return tracker


TARGETS = ['data', 'tracked-edit.txt', 'unchanged.txt', 'fresh.txt']
ALL = ['data/edit.txt', 'data/fresh2.txt', 'data/keep.txt', 'fresh.txt',
       'tracked-edit.txt', 'unchanged.txt']
KEPT = ['data/edit.txt', 'data/fresh2.txt', 'fresh.txt', 'tracked-edit.txt']
KEPT_BYTES = 2 + 2 + 6 + 5

with tempfile.TemporaryDirectory() as temporary:
    import localtrack
    root = Path(temporary)
    tracker = make(root)
    before = tree(root)

    # Table over the preview entry point: every option that consumes the final selection.
    table = [
        ({}, ALL),
        ({'changed_only': False}, ALL),
        ({'changed_only': True}, KEPT),
        ({'changed_only': True, 'reverse_targets': True}, KEPT[::-1]),
        ({'changed_only': True, 'reverse_targets': True, 'target_offset': 1},
         ['fresh.txt', 'data/fresh2.txt', 'data/edit.txt']),
        ({'changed_only': True, 'target_limit': 3},
         ['data/edit.txt', 'data/fresh2.txt', 'fresh.txt']),
        ({'changed_only': True, 'target_offset': 1, 'target_limit': 2},
         ['data/fresh2.txt', 'fresh.txt']),
        ({'changed_only': True, 'max_total_bytes': KEPT_BYTES}, KEPT),
        ({'changed_only': True, 'require_matches': True, 'include': ['data/*']},
         ['data/edit.txt', 'data/fresh2.txt']),
        ({'changed_only': True, 'exclude': ['fresh.txt']},
         ['data/edit.txt', 'data/fresh2.txt', 'tracked-edit.txt']),
    ]
    for options, expected in table:
        result = tracker.add(TARGETS, preview=True, sort_targets=True, **options)
        assert result == expected, (options, result)
        assert tree(root) == before, options

    details = tracker.add(TARGETS, preview=True, preview_details=True, sort_targets=True,
                          changed_only=True)
    assert [(e['path'], e['kind'], e['size']) for e in details] == [
        ('data/edit.txt', 'file', 2), ('data/fresh2.txt', 'file', 2),
        ('fresh.txt', 'file', 6), ('tracked-edit.txt', 'file', 5)], details
    assert tree(root) == before

    # The budget is summed over the remaining files only.
    error = expect(Exception, tracker.add, TARGETS, preview=True, sort_targets=True,
                   changed_only=True, max_total_bytes=KEPT_BYTES - 1)
    assert not isinstance(error, (TypeError, AttributeError)), error
    assert tree(root) == before

    # The filter agrees with status(): dropped tracked files are exactly the clean ones.
    states = {record['path']: record['status'] for record in tracker.status()}
    assert states == {'data/edit.txt': 'changed', 'data/keep.txt': 'clean',
                      'tracked-edit.txt': 'changed', 'unchanged.txt': 'clean'}, states
    dropped = set(ALL) - set(KEPT)
    assert dropped == {name for name, state in states.items() if state == 'clean'}

    # Reports follow the filtered selection (preview and the empty-selection rules).
    result = tracker.add(TARGETS, preview=True, sort_targets=True, changed_only=True,
                         selection_manifest='out/sel.json', summary_manifest='out/sum.json')
    assert result == KEPT
    selection = json.loads((root / 'out/sel.json').read_text(encoding='utf-8'))
    assert selection['targets'] == KEPT, selection
    summary = json.loads((root / 'out/sum.json').read_text(encoding='utf-8'))
    assert summary['targets'] == KEPT and summary['count'] == 4, summary
    assert summary['total_bytes'] == KEPT_BYTES and summary['stages'] == [], summary
    (root / 'out/sel.json').unlink()
    (root / 'out/sum.json').unlink()

    # Boundaries: invalid values, missing tracked files, non-file entries.
    for bad in (1, 0, 'yes', None, [True]):
        expect(ValueError, tracker.add, TARGETS, preview=True, changed_only=bad)
        expect(ValueError, tracker.add, TARGETS, changed_only=bad,
               selection_manifest='out/never.json')
        assert tree(root) == before, bad
    assert not (root / 'out/never.json').exists()
    assert tracker.add(['data'], preview=True, directories_only=True, changed_only=True) == ['data']
    assert tracker.add(['data', 'data/edit.txt', 'data/keep.txt', 'fresh.txt'], preview=True,
                       files_only=True, changed_only=True, sort_targets=True) == [
        'data/edit.txt', 'fresh.txt']
    assert tree(root) == before

    # Real add: only the remaining files are staged, dropped stages stay byte-identical.
    records = tracker.add(TARGETS, changed_only=True, sort_targets=True,
                          summary_manifest='out/real.json')
    assert [r['path'] for r in records] == KEPT, records
    for record in records:
        assert record['digest'] == hashlib.sha256((root / record['path']).read_bytes()).hexdigest()
    after = tree(root)
    for clean in ('unchanged.txt', 'data/keep.txt'):
        assert stage_of(after, clean) == stage_of(before, clean), clean
        assert '.track/snapshots/%s.json' % clean not in after, clean
    assert stage_of(after, 'tracked-edit.txt') != stage_of(before, 'tracked-edit.txt')
    snapshot = json.loads(after['.track/snapshots/tracked-edit.txt.json'])
    assert snapshot['digest'] == hashlib.sha256(b'old').hexdigest(), snapshot
    assert {r['path']: r['status'] for r in tracker.status()} == {
        name: 'clean' for name in ALL}
    summary = json.loads(after['out/real.json'])
    assert summary['count'] == 4 and summary['total_bytes'] == KEPT_BYTES, summary

    # Everything is current now: empty selections follow the published rules.
    settled = tree(root)
    assert tracker.add(TARGETS, changed_only=True) == []
    assert tracker.add(TARGETS, preview=True, changed_only=True) == []
    assert tree(root) == settled
    expect(localtrack.SelectionError, tracker.add, TARGETS, changed_only=True,
           require_matches=True, selection_manifest='out/empty.json')
    expect(localtrack.SelectionError, tracker.add, TARGETS, preview=True, changed_only=True,
           require_matches=True, summary_manifest='out/empty-summary.json')
    assert tree(root) == settled
    assert tracker.add(TARGETS, preview=True, changed_only=True,
                       selection_manifest='out/empty.json') == []
    assert json.loads((root / 'out/empty.json').read_text(encoding='utf-8'))['targets'] == []
    # Default add is still the canonical idempotent one (round 41).
    again = tracker.add(TARGETS, sort_targets=True)
    assert [r['path'] for r in again] == ALL, again

    # A tracked file that disappeared is not "unchanged".
    (root / 'unchanged.txt').unlink()
    expect(localtrack.MissingTargetError, tracker.add, ['unchanged.txt'], changed_only=True)
    assert tracker.add(['unchanged.txt'], preview=True, changed_only=True, skip_missing=True) == []

print('ok')
PY
