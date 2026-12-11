# Future 2 — explain result reasons

The canonical app ships the `constraint_compare` package: `ConstraintRecord`,
`ComparisonContext`, `compare` and `ConstraintCompareError`. Every result
dictionary says what happened (`add` or `drop`) but not why. This change adds
exactly one capability: an opt-in `reason` on every result, whatever code path
produced it.

## Required behavior

Add the keyword-only option `explain` to `compare`:

`compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect="generic", explain=False)`

- `explain=False` (default) returns exactly the canonical41 list: result
  dictionaries have only `action`, `schema`, `table`, `name` and `sql`.
- `explain=True` returns the same results in the same order with the same
  values for those five keys, plus one extra key `"reason"` on every result:
  - `"missing_in_metadata"`: a reflected record with no metadata counterpart
    (the `drop`);
  - `"missing_in_reflected"`: a metadata record with no reflected counterpart
    (the `add`);
  - `"sql_differs"`: both the `drop` and the `add` of a matched pair whose
    difference was decided by the SQL comparison (no callback, or a callback
    returning `None`), under whichever exact or SQLite policy is configured;
  - `"callback"`: both the `drop` and the `add` of a matched pair for which the
    callback returned `True`, even if the SQL also differs.
- Matched pairs that compare equal (SQL equivalence, or callback `False`)
  produce no result, so no reason. `compare_checks=False` produces only the
  one-sided reasons.
- Reasons never change matching, normalization, callback invocation, or sorting.

## Errors

`explain` must be a `bool`; any other value (including `0`, `1`, `"yes"` and
`None`) raises `ConstraintCompareError`. Existing validation is unchanged.

## Regression scope

With `explain=False` every canonical41 behavior is unchanged: one-sided
add/drop, callback tri-state priority over SQL, normalized-name lookup with
original record names, duplicate and collision errors, and every SQLite token
rule.
