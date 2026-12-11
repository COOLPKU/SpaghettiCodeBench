# Future 3 — Case-insensitive function identity

Starting from the completed 41-round `profilerpt` implementation, functions are
identified by their exact name: `Main` and `main` are different functions in
`summarize`, `function_summary`, `filter_function`, and the CLI `--function`,
`--top`, and `--summary` options. Reports collected from several tools often
spell the same function in different cases.

## Change

Add a keyword-only `ignore_case` option (default `False`) to `summarize`,
`function_summary`, and `filter_function`, and an `--ignore-case` flag to the
CLI. With it, two names are the same function when `a.casefold() ==
b.casefold()` (Python's `str.casefold`, so `Straße` and `STRASSE` are the same
function).

- `summarize(report, *, ignore_case=True)`: `function_times` is keyed by the
  casefolded name and sums the times of every spelling. `frame_count` and
  `total_time` are unchanged.
- `function_summary(report, limit=None, *, ignore_case=True)`: rows are
  `(casefolded_name, total_time)`, ordered by descending time, then ascending
  (casefolded) name, truncated to `limit` afterwards.
- `filter_function(report, name, *, ignore_case=True)`: keeps every frame whose
  function casefolds to `name.casefold()`. Frames are returned unchanged (their
  original spelling) in their original order.
- CLI `--ignore-case` (`args.ignore_case`, default `False`): `--function`
  matches case-insensitively; `--top N` ranks the casefolded function groups
  (all frames of the `N` highest-time groups are kept); `--summary` prints one
  `casefolded_name: time` line per group in `function_summary` order.

## Observable contract

- With the default `ignore_case=False` every operation is exactly as before
  (names compared and printed with their original spelling).
- `ignore_case` must be a `bool`; any other value (`0`, `1`, `'yes'`, `None`)
  raises `ValueError` from each of the three functions.
- Reports passed in are never mutated; `filter_function` returns a new report.

## Errors

`ignore_case` that is not a `bool` raises `ValueError`. An invalid `limit` still
raises `ValueError` whether or not `ignore_case` is set.

## Regression scope

Default (case-sensitive) results of `summarize`, `function_summary`,
`filter_function`, and the CLI options `--function`, `--top`, `--summary`, and
`-o/--output` are unchanged.
