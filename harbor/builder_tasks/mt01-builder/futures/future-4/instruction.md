# Future 4 — sql_normalizer pre-comparison hook

The canonical app ships the `constraint_compare` package: `ConstraintRecord`,
`ComparisonContext`, `compare` and `ConstraintCompareError`. With
`compare_sql=True`, matched SQL is compared by SQLite token equivalence when
`dialect == "sqlite"` and exactly on every other dialect. This change adds
exactly one capability: a caller-supplied rewrite of each SQL string that runs
before that comparison, whichever comparison policy is configured.

## Required behavior

Add the keyword-only option `sql_normalizer` to `compare`:

`compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect="generic", sql_normalizer=None)`

- `sql_normalizer` is `None` or a callable taking one `str` and returning a
  `str`. `None` preserves canonical41.
- The hook participates only where canonical41 would compare the SQL of a
  matched pair: `compare_sql=True`, `compare_checks` is not `False`, and the
  callback is absent or returned `None`. There, `sql_normalizer(old_sql)` and
  `sql_normalizer(new_sql)` are computed from the two records' own `sql`, and
  the two returned strings are then compared by the configured policy:
  SQLite token equivalence when `dialect == "sqlite"`, exact equality
  otherwise.
- The hook is never called when `compare_sql=False`, for one-sided records,
  when `compare_checks=False`, or for a pair whose callback returned `True` or
  `False`. Callback `True`/`False`/`None` priority over SQL is unchanged.
- The hook affects the decision only. Result dictionaries and callback
  arguments keep each record's original `sql`.
- Name normalization, matching keys, ordering and the shape of results are
  unchanged.

## Errors

- A `sql_normalizer` that is neither `None` nor callable raises
  `ConstraintCompareError`.
- When the hook is called and returns a value that is not a `str`,
  `compare` raises `ConstraintCompareError`, under both the exact and the SQLite
  policy.
- Exceptions raised by the hook propagate unchanged.

## Regression scope

With `sql_normalizer=None` every canonical41 behavior is unchanged: one-sided
add/drop, callback tri-state priority, normalized-name lookup with original
record names, duplicate and collision errors, origin validation, and every
SQLite token rule. Inputs are not mutated.
