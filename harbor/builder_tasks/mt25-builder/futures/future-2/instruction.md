# Future 2: prune unreferenced cache objects

The canonical product in `localtrack` stores every tracked content once at
`.track/cache/<sha256>` (rounds 1, 31), lets several stages share one object,
retains the cache object of the single previous-stage snapshot until the next
update or rollback (rounds 33-35), and reports `cache_missing` for absent
objects without repairing them (round 36).

Add exactly one behavior: `Tracker.prune_cache(*, preview=False)` removes the
cache objects that no stage and no snapshot refers to.

## Observable contract

- A cache object is *referenced* when its digest equals the `digest` of any
  stage record under `.track/stages` or of any previous-stage snapshot under
  `.track/snapshots`. A snapshot therefore keeps its object alive even when no
  stage uses it any more, and an object shared by several stages stays as long
  as one of them refers to it.
- A candidate is a regular file directly inside `.track/cache` whose name is
  64 lowercase hexadecimal characters. Every other entry in `.track/cache` is
  never touched and never reported.
- The call returns the path-sorted list of repository-relative paths
  `.track/cache/<digest>` of all unreferenced candidates and removes exactly
  those files. With `preview=True` it returns the same list and removes
  nothing. A second call returns `[]`.
- Everything else keeps its exact bytes: sources, stages, snapshots,
  referenced cache objects and all other entries.
- Afterwards the repository still behaves canonically: `status` reports no
  `cache_missing` for tracked paths whose object was referenced, `rollback`
  still restores previous snapshots, and adding content whose object was
  pruned stores it again.
- Without a `.track/cache` directory the call returns `[]` and creates
  nothing.

## Errors and boundaries

- A `preview` value that is not a `bool` raises `ValueError` before anything
  is read or removed.
- If a stage or snapshot file cannot be parsed as a JSON object with a string
  `digest`, the call raises `ValueError` (with or without `preview`) and
  removes nothing, because references can no longer be established.

## Regression scope

Round 31 cache sharing, round 33 snapshot retention, rounds 34/35 rollback,
round 36 `cache_missing` and round 37 failure safety stay identical.
