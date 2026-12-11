# Future 5 — duplicates resolution policy

The canonical app ships the `constraint_compare` package: `ConstraintRecord`,
`ComparisonContext`, `compare` and `ConstraintCompareError`. Two records of the
same source that share a lookup key (an exact `(schema, table, name)` duplicate,
or a collision after `name_normalizer`) are always an error. This change adds
exactly one capability: a policy that resolves such duplicates instead.

## Required behavior

Add the keyword-only option `duplicates` to `compare`:

`compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect="generic", duplicates="error")`

- `duplicates` is one of the strings `"error"`, `"first"`, `"last"`.
  `"error"` (default) is canonical41: any duplicate in either source raises
  `ConstraintCompareError`.
- `"first"` / `"last"` keep, for every lookup key of a source, the first / last
  record of that source's iterable (iteration order) and discard the others.
  The policy applies to each source independently and to both kinds of
  duplicate: exact key duplicates, and name collisions produced by
  `name_normalizer`.
- Discarded records take no part in the comparison: they are never matched,
  never passed to a callback, and never reported as a one-sided `add` or
  `drop`. The surviving record is matched, compared (callback decisions, exact
  or SQLite SQL comparison, `compare_checks=False` skipping) and reported with
  its own original schema, table, name and sql exactly as any other record.
- Every record is still validated, discarded ones included: it must be a
  `ConstraintRecord`, its `origin` must be valid and belong to its iterable, and
  `name_normalizer` must return a valid result for it. Records with different
  tables or schemas are not duplicates of each other.

## Errors

`duplicates` must be exactly one of the three strings; any other value raises
`ConstraintCompareError`. Every other validation error keeps its canonical41
type, whatever the `duplicates` value.

## Regression scope

With `duplicates="error"` every canonical41 behavior is unchanged. Inputs
without duplicates behave identically under all three policies: one-sided
add/drop, callback tri-state priority over SQL, normalized-name lookup with
original record names, ordering, and every SQLite token rule.
