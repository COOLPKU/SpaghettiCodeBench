# Future 1: changed-only selection filter

The canonical product in `localtrack` selects targets in `Tracker.add`
through one filter pipeline (rounds 5-19, 38, 39), orders and paginates them
(rounds 16-19), enforces `require_matches` and `max_total_bytes` (rounds 20,
40), and then either previews (rounds 25-27), writes reports (rounds 28/29) or
stages the files (rounds 1, 30-33, 41). Round 32 `status` classifies tracked
paths as `clean`, `changed` or `missing`.

Add exactly one behavior: `add` accepts an opt-in `changed_only=False`
selection filter that drops files whose tracked content is already current.

## Observable contract

- `changed_only=True` removes every selected regular file that is tracked and
  `clean` in the sense of `status()` (it has a stage and its current SHA-256
  equals the staged digest). Untracked files and tracked files whose bytes
  differ stay selected. Entries that are not regular files (for example the
  directories returned by `directories_only=True`) are not affected.
- It is a selection filter like `include`, `exclude` and `min_bytes`: it acts
  after directory expansion and deduplication and before `sort_targets`,
  `reverse_targets`, `target_offset`, `target_limit`, `require_matches`,
  `max_total_bytes`, previews, reports and stage writes. Everything that
  consumes the final selection sees only the remaining files: the `preview`
  list, `preview_details`/`preview_hashes` entries, the `selection_manifest`
  `targets`, the `summary_manifest` `targets`/`count`/`total_bytes`, the budget
  sum and the empty-selection check.
- A real `add(..., changed_only=True)` returns stage records only for the
  remaining files, creates or updates only those stages (round 33 snapshots
  included), and leaves the stage, snapshot and cache bytes of the dropped files
  exactly as they were.
- With `changed_only=False` or omitted, behavior is exactly the canonical one,
  including the round 41 idempotent record returned for unchanged files.

## Errors and boundaries

- A `changed_only` value that is not a `bool` (including `None`, `1` and
  strings) raises `ValueError` before any file is read or written.
- A selected tracked path that no longer exists is not "unchanged": without
  `skip_missing` it still raises `MissingTargetError`, with `skip_missing=True`
  it is dropped as in round 11.
- `require_matches=True` raises `SelectionError` when only unchanged files were
  selected, and then no stage, cache or report byte is written.

## Regression scope

Rounds 5-20 selection, 25-29 preview and reports, 32 status, 33 snapshots, 40
budget and 41 idempotent add stay identical when the flag is off.
