# Future 5 — One frame-selection pipeline for the library and the CLI

Starting from the completed 41-round `profilerpt` implementation, frames can be
selected by function (`filter_function`, CLI `--function`), by file suffix
(`filter_file`), by minimum frame time (`filter_min_time`), and the CLI can keep
only the `--top N` highest-time functions. Only `--function` and `--top` are
reachable from the command line, and nothing combines the selections in one
place.

## Change

Add `filter_report(report, *, function=None, file=None, min_time=None,
top=None)` and expose the two missing selections on the CLI as `--file SUFFIX`
(`args.file`) and `--min-time SECONDS` (`args.min_time`), both defaulting to
`None`. `main` must select frames through the same rule as `filter_report`.

`filter_report` returns a new report holding the frames that survive these
steps, applied in this order (a step whose argument is `None` is skipped):

1. `function`: frames whose function is exactly that name (`filter_function`);
2. `file`: frames whose `file` ends with that suffix (`filter_file`);
3. `min_time`: frames whose own `time` is `>= min_time`, applied per frame
   before any aggregation (`filter_min_time`);
4. `top`: all frames of the `top` highest-time functions, ranked by
   `function_summary` over the frames that survived steps 1-3; the kept frames
   retain their original order.

On the CLI the options combine exactly like the keyword arguments
(`--function`, `--file`, `--min-time`, `--top`), for `--summary` output, for
frame rendering (`--format text|json|speedscope`), and for `-o/--output`.

## Observable contract

- With every argument `None`, the returned report has the same frames in the
  same order; the report passed in is never mutated and the result does not
  share its `frames` list with it.
- Ranking for `top` happens after steps 1-3, so for example `--file lib.py
  --top 1` keeps the highest-time function among the frames from `lib.py`
  files, not the overall top function.
- `--min-time` takes a decimal number of seconds (`2`, `1.5`); a frame whose
  time equals it is kept; `0` keeps every frame.
- `--summary` still prints one `function_name: time` line per remaining
  function in `function_summary` order; an empty selection prints no lines.

## Errors

- `filter_report`: `min_time` must be `None` or a finite non-negative `int` or
  `float` (not a `bool`), and `top` must be `None` or a non-negative `int`
  (not a `bool`); otherwise `ValueError`.
- CLI: a `--min-time` value that is negative, `nan`, infinite, or not a number
  is a usage error: `main` raises `SystemExit` or `ValueError`, prints nothing
  to standard output, and creates no output file.
- Unreadable or invalid input files keep raising `ValueError` whose message
  begins with `cannot load report`, with or without the new options.

## Regression scope

Without the new options the CLI behaves as in earlier rounds (`--function`,
`--top`, `--summary`, `--format`, `-o`), and `filter_function`, `filter_file`,
and `filter_min_time` are unchanged.
