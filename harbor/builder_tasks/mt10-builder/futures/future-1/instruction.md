# Future 1 — Report metadata that survives the whole pipeline

Starting from the completed 41-round `profilerpt` implementation, a report is
`{'frames': [...]}`. Reports built, loaded, filtered, ordered, and serialized
by the library carry only frames today.

## Change

A report may carry an optional top-level `meta` entry: a mapping (string keys,
JSON-compatible values, possibly nested) describing where the report came from.
Add it consistently across the existing operations:

- `make_report(frames, *, meta=None)`: when `meta` is given the report also has
  a `meta` key holding an independent deep copy of it (an empty mapping is a
  valid `meta`); when `meta` is `None` the report has no `meta` key at all.
- `validate_report(report)`: a `meta` key, when present, must be a mapping;
  anything else (including `None`) raises `ValueError`.
- `load_report(path)`: a JSON file with a `meta` object loads with `meta`
  intact; a non-object `meta` raises `ValueError`.
- `filter_function`, `filter_file`, `filter_min_time`, and `order_frames`: the
  returned report carries an independent deep copy of the source report's
  `meta` (equal to it, sharing no nested object with it); when the source has no
  `meta`, the result has no `meta` key.
- `render_json(report, ...)` (and `render(report, 'json')`): the JSON document
  contains the `meta` object when the report has one and no `meta` key when it
  has none. `write_report(path, report, 'json')` followed by `load_report(path)`
  therefore round-trips `meta`.
- `summarize`, `function_summary`, `render_text`, and `render_speedscope` ignore
  `meta`: their results are identical to those for the same frames without it.

## Observable contract

- Filtering or ordering keeps the frames, order, and selection semantics
  published in earlier rounds; only `meta` is new.
- No operation mutates the report passed in, including its `meta`.
- Changing a returned report's `meta` (or a nested list or mapping inside it)
  never changes the source report's `meta`, and changing the `meta` passed to
  `make_report` afterwards never changes the report.

## Errors

A non-mapping `meta` passed to `make_report`, present in a report given to
`validate_report`, or present in a loaded file raises `ValueError`.

## Regression scope

Reports without `meta` behave exactly as before in every operation above.
