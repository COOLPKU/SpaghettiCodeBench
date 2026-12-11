# Future 2 — Case-insensitive identifier policy

The SQLite batch migration library is complete (rounds 1–41). SQLite treats
table, column and index names case-insensitively, but every planning check in
the library (`add_column`, `rename_column`, `drop_column`, `create_index`,
`drop_index`, `rename_index`, and the index planning that `apply` runs) compares
names with exact spelling, so a request such as adding `NAME` to a table that
already has `name` is only rejected by SQLite in the middle of the rebuild.

Add exactly one capability: an opt-in case-insensitive identifier policy.

## API

```python
Plan(connection, table, *, copy_from=None, reorder=(), new_name=None, ignore_case=False)
```

`ignore_case` is a new keyword-only option; its default `False` keeps every
published behavior exactly as it is (names compare by exact spelling).

## Contract

With `ignore_case=True`, two identifiers are the same when `a.lower() ==
b.lower()`. The policy applies consistently to every operation on that plan:

- `add_column`: a name matching a reflected column raises `CommandError`
  containing `already exists`; a name matching an earlier addition raises
  `already added`; `insert_before` / `insert_after` anchors match reflected and
  earlier added columns in any spelling (an unmatched anchor still raises
  `unknown anchor`, supplying both anchors still raises `conflicting placement`).
  The added column keeps the spelling it was created with.
- `rename_column(plan, old, new)`: `old` matches a reflected column in any
  spelling (otherwise `unknown column`) and the declared column is renamed;
  `new` colliding in any spelling with a different reflected column, an added
  column or an earlier rename target raises `already in use`. Renaming a column
  to a different spelling of its own name (`name` -> `NAME`) is valid and the
  rebuilt column is declared with the new spelling.
- `drop_column(plan, name)`: `name` matches a reflected column in any spelling,
  otherwise `unknown column`.
- `create_index`: the requested columns match the final target columns in any
  spelling, and the index is created over the target column spelling; unmatched
  names raise `unknown columns` (sorted, unique) exactly as before. A requested
  index name matching a reflected or earlier queued index name in any spelling
  is a collision: `already in use`, or skipped when `if_not_exists` is true.
- `drop_index` and `rename_index` match reflected and queued index names in any
  spelling (an unmatched old name for `rename_index` still raises `unknown
  index`). Created indexes keep the spelling given for the new name.

Every rejection is a `CommandError` raised before any DDL runs and leaves the
database untouched.

## Errors

`CommandError` as listed above. With `ignore_case=False` a case variant is a
different name for planning purposes: it is not rejected by the library, and SQLite
itself then fails the rebuild with `sqlite3.OperationalError` (duplicate column or
index name), which `apply` propagates after the published full rollback.

## Regression scope

Exact-spelling behavior (including the `unknown column`, `unknown anchor`,
`unknown columns` and `already ...` errors), placement, index preservation,
CHECK preservation, primary keys, rollback and the default `ignore_case=False`
are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It drives
`add_column`, `rename_column`, `drop_column`, `create_index`, `drop_index` and
`rename_index` with differently spelled names, checks the accepted rebuilds
(column order, rows, index definitions) and every rejection (error text
fragment, database untouched), runs one plan that combines all operations, and
confirms that `ignore_case=False` keeps exact-spelling behavior.
