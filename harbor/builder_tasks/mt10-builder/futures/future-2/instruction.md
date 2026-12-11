# Future 2 — One finite-time rule for every operation that reads frame times

Starting from the completed 41-round `profilerpt` implementation, round 5
rejects negative frame times in `validate_report`, but other operations accept
frames whose `time` is a boolean, `NaN`, infinite, or not a number at all, and
then produce silently wrong totals or rankings.

## Change

A frame `time` is valid if and only if it is an `int` or `float` (never a
`bool`), is finite, and is not negative. Every operation that reads frame times
must enforce this one rule and raise `ValueError` for a frame with any other
`time`:

- `validate_report(report)` and `load_report(path)`
- `report_duration(report)`, `summarize(report)`, `function_summary(report, limit=None)`
- `filter_min_time(report, threshold)` and `order_frames(report)`
- `render_text(report)`, `render_speedscope(report)`, and therefore
  `render(report, 'text')`, `render(report, 'speedscope')`, and
  `write_report(path, report, 'text' | 'speedscope')`
- `main(argv)`, for an input file whose frame has an invalid `time`

`make_frame`, `make_report`, and `render_json` are not required to check times.

## Observable contract

- An invalid `time` (`True`, `False`, `NaN`, `inf`, `-inf`, negative numbers,
  strings, `None`, lists) raises `ValueError`, whichever frame of the report
  carries it.
- `0` and `0.0` are valid times, as are positive ints and floats.
- `write_report` with such a report raises `ValueError` before touching the
  destination: a missing destination is not created and an existing
  destination keeps its bytes.
- `main` with such an input file raises `ValueError`, prints nothing to
  standard output, and does not create the `-o` output file.
- A `.json` input file may spell invalid times with the tokens Python's `json`
  module accepts (`NaN`, `Infinity`, `-Infinity`, `true`, `null`, ...).
  `load_report` raises `ValueError` for them.

## Errors

Only `ValueError` is acceptable for an invalid time. Existing `ValueError`
cases (invalid `limit`, unknown format, malformed input) keep their behavior.

## Regression scope

Reports whose times are all valid produce exactly the results published in
earlier rounds in every operation above.
