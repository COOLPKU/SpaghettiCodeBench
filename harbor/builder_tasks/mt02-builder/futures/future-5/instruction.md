# Future 5 — Idempotent migration plans

The SQLite batch migration library is complete (rounds 1–41). A migration
written with `add_column`, `rename_column`, `drop_column`, `create_index` and
`rename_index` can only be run once: running it again on the already migrated
table fails because the added column exists, the dropped column is gone, the old
index name no longer exists, and so on.

Add exactly one capability: an opt-in idempotent mode so the same migration can
be re-run safely.

## API

```python
Plan(connection, table, *, copy_from=None, reorder=(), new_name=None, idempotent=False)
```

`idempotent` is a new keyword-only option. Its default `False` keeps every
published behavior and error exactly as it is.

## Contract

With `idempotent=True`, an operation whose requested outcome already holds in
the reflected table is skipped instead of raising. Operations that cannot be an
already-applied step keep raising the published errors.

- `add_column(plan, column, ...)`: when `column.name` is already a reflected
  column, the call returns without queuing anything and without any further
  check. A name that is not a reflected column is validated exactly as before
  (`already added`, `requires a default`, `conflicting placement`, `unknown
  anchor`, ...).
- `drop_column(plan, name)`: when `name` is not a reflected column, the call
  returns without queuing anything. Reflected names queue as before.
- `rename_column(plan, old, new)`: when `old` is not a reflected column but `new`
  is, the rename is already done and the call returns without queuing anything.
  When neither is a reflected column it raises `unknown column`. When `old` is
  reflected the published checks (including `already in use`) apply.
- `create_index(plan, name, columns, ...)`: when, at `apply`, the name is
  already used by a reflected or earlier queued index with the same final column
  tuple and the same uniqueness, the request is skipped; a request with the same
  name and a different definition still raises `already in use` (and
  `if_not_exists` keeps its published meaning). Column validation is unchanged.
- `rename_index(plan, old, new)`: when, at `apply`, `old` names no index but
  `new` names an existing index (reflected or queued, after drops), the rename is
  skipped; otherwise a missing `old` still raises `unknown index`.
- `drop_index` already tolerates unknown names and is unchanged.
- `apply`: when, after all skips, the planned table is identical to the
  reflected table (same columns in the same order with the same type, NOT NULL,
  default and key flags, the same final table name) and the planned indexes are
  identical to the reflected ones (same names, column tuples, uniqueness), the
  plan is already satisfied: `apply` executes no DDL or DML statement at all
  (no `CREATE`, `INSERT`, `DROP`, `ALTER`), leaves `sqlite_master` byte for byte
  unchanged, and returns the plan. A plan with anything left to do rebuilds
  normally, so a half-applied table converges to the same schema and rows as a
  fresh run. Plans with `idempotent=False` always rebuild, even when nothing
  changes.

All checks that run before DDL still run before the no-op decision, so planning
errors are never hidden by it.

## Errors

The published `CommandError`s, unchanged, for everything that is not an
already-applied step; `sqlite3` errors and rollback as in round 40.

## Regression scope

Default (`idempotent=False`) planning and errors, placement, index and CHECK
preservation, primary keys, `new_name`, rollback and the plan returned by
`apply` are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It runs one migration
(rename, drop, add with placement, create index, rename index) three times on
the same table and checks the re-runs execute no DDL/DML and leave
`sqlite_master` untouched, converges several half-applied tables, checks that
real work and `new_name` still rebuild, that default mode still raises each
published error, and that idempotent mode still rejects non-re-run requests.
