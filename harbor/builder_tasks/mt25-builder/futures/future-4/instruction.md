# Future 4: untrack paths

The canonical product in `localtrack` keeps one stage per tracked path under
`.track/stages` (rounds 1, 30), shares content-addressed cache objects between
paths (round 31), retains at most one previous-stage snapshot per path under
`.track/snapshots/<relative-path>.json` (round 33), reports tracked paths
through `status` (round 32), restores them with `rollback` (rounds 34/35), and
commits multi-file changes all-or-nothing (rounds 35, 37).

Add exactly one behavior: `Tracker.untrack(paths, *, preview=False)` stops
tracking the selected paths without touching any content.

## Observable contract

- `paths` is a required sequence of repository-relative targets. A target
  selects every tracked path equal to it or below it on a path-component
  boundary (`data` selects `data/x` but not `data2/x`). Duplicate or
  overlapping targets select each tracked path once.
- The call removes the stage and the snapshot (if any) of every selected path and
  returns the path-sorted list of the repository-relative paths it untracked.
  Source files, cache objects (including objects that become unreferenced or
  that other paths share) and the stages and snapshots of all other paths keep
  their exact bytes.
- A tracked path whose source file no longer exists can be untracked.
- Afterwards the path is simply untracked: `status()` no longer lists it,
  `rollback()` over the remaining tracked paths never restores it, and a later
  `add` tracks it as new (fresh stage, and no snapshot even if the bytes
  changed in the meantime).
- With `preview=True` the call returns the same list and changes nothing.
- The removal is all-or-nothing: either every selected stage and snapshot is
  removed or none.

## Errors and boundaries

- A target that selects no tracked path raises `MissingTargetError` (round 3)
  before anything is removed, even when other targets are valid and also with
  `preview=True`.
- Targets that escape the repository (absolute outside paths, `..`) raise
  `PathError` (round 4) before anything is removed.
- A non-boolean `preview` raises `ValueError` before anything is removed.

## Regression scope

Round 31 cache sharing, round 33 snapshot rules, rounds 34/35 rollback, round
32 `status` and round 41 idempotent `add` stay identical for paths that remain
tracked.
