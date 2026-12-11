# Future 3 — Atomic bulk column renames

The SQLite batch migration library is complete (rounds 1–41). `rename_column(plan,
old_name, new_name)` queues one rename after checking that the old name is a
reflected column and that the new name is not already reserved; `apply` maps the
queued renames over the source columns.

Add exactly one capability: queue several renames as one validated unit.

## API

```python
def rename_columns(plan, mapping) -> None
```

## Contract

- `mapping` is a mapping (anything with `.items()`) of existing source column
  names to new names. On success every pair is appended to `plan.renames` in
  mapping iteration order; the rebuilt table uses all of them.
- The call is all-or-nothing. Validation of the whole mapping happens before
  any pair is appended, so a rejected mapping leaves `plan.renames` exactly as
  it was and executes nothing.
- Every key must be a reflected source column (`CommandError` containing
  `unknown column` otherwise) and must not already be renamed by a queued
  `rename_column` / `rename_columns` call (`CommandError` containing `already
  renamed`).
- Every new name must be a non-empty string, unique within the mapping
  (`CommandError` containing `unique`), and must not collide with any current
  source column, any queued added column, or any target of an already queued
  rename (`CommandError` containing `already in use`). In particular a swap
  (`{"a": "b", "b": "a"}`) and a cycle are rejected: a target that is still a
  live column name can never be produced, even though the final set of names
  would be a permutation. A no-op pair `{"a": "a"}` is accepted.
- An empty mapping, or a non-mapping argument, raises `CommandError`.
- Because the mapping is applied in one plan, the rename never passes through
  an intermediate schema: the rebuild creates the target table once with the
  final names.

## Errors

`CommandError` for the validation cases above; the database is not modified.

## Regression scope

Single `rename_column` semantics, additions, drops, reordering, index mapping
through renames, CHECK preservation and rollback are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It applies a disjoint
two-pair mapping and checks column order and values, then verifies that a swap,
a cycle, a mapping with an unknown key, duplicate targets, a target colliding
with a queued addition and a target colliding with an earlier rename are all
rejected without partial state, and that single renames still work.
