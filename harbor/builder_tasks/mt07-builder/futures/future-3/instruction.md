# Future 3 — selectable tag columns in the record-to-point bridge

The canonical app ships the `fluxslice` package. Query records reach the writer
through three bridge entry points: `Point.from_flux_record(record)`,
`Point.from_flux_records(records)` and `TableList.to_points()`. Today every
column that is not `result`, `table` or underscore-prefixed becomes a tag. This
change adds exactly one capability: choosing which columns become tags, with the
same rule applied by all three entry points.

## Required behavior

Add an optional keyword `tags=None` to `Point.from_flux_record`,
`Point.from_flux_records` and `TableList.to_points`.

- `tags=None` (the default) keeps canonical41 behavior exactly.
- Otherwise `tags` is a `list` or `tuple` of column labels. Only the listed
  columns become tags, and each record contributes the listed labels it actually
  has. A listed label that is absent from a record is skipped for that record; a
  present label whose value is `None` is handled exactly as the unrestricted
  conversion handles it. Tags are inserted in the order of `tags`. An empty
  sequence yields points without tags. Unlisted columns are dropped; they never
  become tags or fields.
- Measurement, field, `_value` and `_time` handling, and every other rule of the
  unrestricted conversion, are unchanged.
- `from_flux_records` merges records into one point by the same series rule as
  before, but the series is judged by measurement, time and the **selected** tags
  only. Records that differ solely in an unlisted column therefore merge, while
  differing values of a listed tag, a conflicting field value or empty input
  still raise `ValueError`.
- `to_points(tags=...)` still returns one new `Point` per record in flattened
  table-then-record order, and `[]` for an empty list.
- Source records, tables and the `tags` argument are never modified, and returned
  points do not alias record values.

## Errors

`ValueError`, raised before any record is converted, when `tags` is not `None`
and is not a `list`/`tuple` (a bare `str`, a `set` and a `dict` are rejected), or
when it contains a non-`str` or empty label, a repeated label, or a system
column label (`result`, `table`, or any label starting with `_`). This applies
to all three entry points, including `to_points` on an empty `TableList`.
Invalid records still raise `ValueError` exactly as in canonical41.

## Regression scope

`Point.from_flux_record`, `from_flux_records` and `TableList.to_points` without
`tags`, line-protocol escaping/order/precision, `to_dict` / `from_dict`,
`Point.copy`, table transforms, ordinary CSV import and export, and every
`WriteApi` / `HttpTransport` behavior (including `write_points` fed by
`to_points`) remain exactly as in canonical41 and must keep passing.
