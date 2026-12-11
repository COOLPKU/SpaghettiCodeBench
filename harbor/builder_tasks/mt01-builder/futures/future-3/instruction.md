# Future 3 — direction reverse comparison

The canonical app ships the `constraint_compare` package: `ConstraintRecord`,
`ComparisonContext`, `compare` and `ConstraintCompareError`. `compare` reports
the changes that turn the reflected state into the metadata state. This change
adds exactly one capability: the opposite report, the changes that would turn
the metadata state back into the reflected one.

## Required behavior

Add the keyword-only option `direction` to `compare`:

`compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect="generic", direction="forward")`

- `direction="forward"` (default) is canonical41, unchanged.
- `direction="reverse"` keeps every matching, normalization, callback and SQL
  decision of canonical41 (which pairs match, which differ, which are equal) but
  reports them from the other side. The iterables are **not** swapped: the first
  argument still holds `origin="reflected"` records and the second
  `origin="metadata"` records.
  - a reflected record with no metadata counterpart is reported as `add`;
  - a metadata record with no reflected counterpart is reported as `drop`;
  - a matched pair that differs (SQL comparison, or callback `True`) is
    reported as `drop` of the **metadata** record and `add` of the
    **reflected** record;
  - every result carries the schema, table, name and sql of the record it
    reports, never of its counterpart;
  - pairs that compare equal (SQL equivalence, callback `False`) and
    `compare_checks=False` pair skipping behave as in `forward`.
- Callbacks are invoked exactly as in `forward`:
  `callback(context, reflected_record, metadata_record)` with the same context,
  the same record objects and the same `True`/`False`/`None` meaning.
- The canonical sort key `(schema or '', table, name, action-order)` with
  `drop` before `add` is applied to the reported result dictionaries' own
  fields, so a replacement whose two names differ under `name_normalizer` is
  ordered by those names.

## Errors

`direction` must be exactly the string `"forward"` or `"reverse"`; any other
value raises `ConstraintCompareError`. All existing validation (record origin,
duplicate and normalized-name collision, normalizer results, callback returns)
applies identically in both directions.

## Regression scope

`direction="forward"` preserves canonical41: one-sided add/drop, callback
tri-state priority over SQL, normalized-name lookup with original record names,
and every SQLite token rule. Inputs are not mutated.
