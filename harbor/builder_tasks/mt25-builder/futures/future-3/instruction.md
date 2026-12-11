# Future 3: untracked files in status

The canonical product in `localtrack` selects files for `add` by expanding
directory targets recursively (rounds 2, 5, 38), resolving every target inside
the repository (round 4), and previews exactly that selection (round 25).
Round 32 `status(targets=None)` reports the state of tracked paths only, with
the `cache_missing` extension of round 36.

Add exactly one behavior: `status` accepts an opt-in
`include_untracked=False` flag that also lists files that are selected but not
tracked yet.

## Observable contract

- `Tracker.status(targets=None, include_untracked=False)` keeps its positional
  `targets` argument. With `include_untracked=False` (or omitted) the result
  is exactly the canonical one.
- With `include_untracked=True` the result additionally contains one record
  `{path, status}` with `status == 'untracked'` for every regular file selected
  by `targets` that has no stage. `path` is repository-relative; an untracked
  record never reports `cache_missing` as `True`.
- Selection: `targets=None` selects the whole repository. Otherwise each target
  is resolved as `add` resolves it: a directory is expanded recursively to its
  regular files (hidden files included, `.track` never scanned), a regular file
  selects itself, duplicates collapse, and a target that names nothing on disk
  (and no stage) contributes nothing and is not an error. The untracked paths
  are therefore exactly the paths `add(targets, preview=True)` would select that
  have no stage.
- Tracked paths keep their canonical `clean`/`changed`/`missing` records
  (including tracked files that no longer exist). No path appears twice.
  Records of both kinds form one list sorted by `path`.
- `status` stays read-only: it creates no `.track` directory, stage, cache
  object or report, and no file changes.
- After `add` stages a file it is reported as tracked, not untracked.

## Errors and boundaries

- A non-boolean `include_untracked` raises `ValueError` before anything is read.
- Targets that escape the repository (absolute outside paths, `..`, symlinks
  resolving outside) raise `PathError` exactly as in `add`, also when mixed with
  valid targets.

## Regression scope

Round 32 classification and ordering, round 36 `cache_missing`, round 4
boundaries, round 25 preview and round 41 idempotent add stay identical.
