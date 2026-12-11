# Future 5: cap on newly tracked files

The canonical product in `localtrack` runs every `add` through one selection
pipeline (filters, ordering, pagination of rounds 5-19, 38, 39, manifests of
rounds 21-24), checks `require_matches` and `max_total_bytes` before any write
(rounds 20, 40), and then previews (rounds 25-27), writes reports (rounds
28/29) or stages files (rounds 1, 30-33, 41). A path is *tracked* when it has a
stage.

Add exactly one behavior: `add` accepts an opt-in `max_new_stages=None`
budget for the number of paths that would become tracked for the first time.

## Observable contract

- The *new* paths of a call are the regular files of the final selection that
  have no stage yet. Files that are already tracked, whether unchanged (round
  41) or changed (round 33 update with snapshot), are not new, and neither are
  directories returned by `directories_only=True`. A new file whose bytes equal
  an existing cache object is still new.
- The budget is checked on the final selection (after filters, ordering,
  `target_offset`, `target_limit`, manifests and directory expansion, and after
  the `require_matches` and `max_total_bytes` checks) and before anything is
  previewed, reported, staged or cached. Equality is allowed: `max_new_stages=0`
  admits calls whose selection contains only tracked files.
- The check applies to real adds and to `preview=True` (including
  `preview_details` and `preview_hashes`), so a preview that succeeds can be
  followed by the same real call.
- `None` (the default) disables the budget; behavior is then exactly canonical.

## Errors and boundaries

- A selection with more new paths than the budget raises `SelectionError`
  before any stage, cache object, snapshot or report is written; in
  particular, already tracked files of the same call are not updated and no
  `selection_manifest` or `summary_manifest` appears.
- A value that is not a non-negative `int` (`bool`, negative numbers,
  floats, strings) raises `ValueError` before side effects, independently of
  what the call would select.

## Regression scope

Rounds 5-20 selection, 21-24 manifests, 25-29 preview and reports, 33
snapshots, 40 budget and 41 idempotent add stay identical when the budget is
absent or not exceeded.
