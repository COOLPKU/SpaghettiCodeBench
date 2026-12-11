# Future 1 — schema_normalizer lookup key

The canonical app ships the `constraint_compare` package: `ConstraintRecord`,
`ComparisonContext`, `compare` and `ConstraintCompareError`. Matching keys are
`(schema, table, name)`; `name_normalizer` already rewrites the name part of the
key. This change adds exactly one capability: the same kind of rewrite for the
schema part, so that spellings such as `"main"` and `None` can denote one schema.

## Required behavior

Add the keyword-only option `schema_normalizer` to `compare`:

`compare(reflected, metadata, compare_checks=True, name_normalizer=None, compare_sql=False, dialect="generic", schema_normalizer=None)`

- `schema_normalizer` is `None` or a callable. `None` preserves canonical41.
- When callable, it is called as `schema_normalizer(record.schema)` for every
  record of both sources, including records whose schema is `None`. Its result
  replaces the schema in the lookup key, giving
  `(normalized_schema, table, normalized_name)`. `name_normalizer` still
  applies to the name part; the table part is never rewritten.
- It rewrites lookup keys only. Result dictionaries, callback record arguments
  and `context.schema` (the reflected record's own schema) keep the original,
  unnormalized schema.
- The new key governs everything that is keyed: matched pairs (callback
  decisions, exact and SQLite SQL comparison, `compare_checks=False`
  skipping), one-sided adds and drops, and duplicate detection. Two records of
  the same source that share a normalized key raise `ConstraintCompareError`.
- Results keep the canonical sort key `(schema or '', table, name, action-order)`
  computed from each result dictionary's own fields. A replacement whose two
  sides have different schemas is therefore ordered by those fields and its
  drop and add need not be adjacent.

## Errors

- A `schema_normalizer` that is neither `None` nor callable raises
  `ConstraintCompareError`.
- A normalizer result that is neither `None` nor a non-empty `str` raises
  `ConstraintCompareError`, for either source and for matched as well as
  one-sided records.
- Exceptions raised by the normalizer propagate unchanged.

## Regression scope

With `schema_normalizer=None` every canonical41 behavior is unchanged: origin
validation, duplicate and name-collision errors, callback tri-state priority,
original record names in results, and every SQLite token rule. Inputs are not
mutated.
