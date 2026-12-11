# Future 1 — Explain a rebuild without executing it

The SQLite batch migration library is complete (rounds 1–41). `Plan` reflects a
live table, `add_column` / `rename_column` / `drop_column` queue column changes,
`create_index` / `drop_index` / `rename_index` queue index changes, `new_name`
selects the destination table, and `apply(plan)` rebuilds the table inside a
`SAVEPOINT sqlitebatch` transaction.

Add exactly one capability: a dry run that reports the rebuild SQL.

## API

```python
def explain(plan) -> tuple[str, ...]
```

## Contract

- `explain(plan)` returns a tuple of the DDL/DML statements `apply` would run,
  in execution order, and executes none of them.
- The report excludes the `SAVEPOINT` / `ROLLBACK TO` / `RELEASE` transaction
  control statements; it contains only the rebuild statements.
- Planning is shared with `apply`, so the statement list reflects the current
  plan exactly: the target column order (including renames, drops, additions,
  repositioning and reordering), the preserved named table `CHECK` clauses,
  reflected indexes after drops/renames, and queued index requests. The four
  table statements come first, in this order: `CREATE TABLE` for the temporary
  name, `INSERT INTO <temp> ... SELECT ... FROM <table>`, `DROP TABLE
  <table>`, `ALTER TABLE <temp> RENAME TO <final_name>`. One `CREATE [UNIQUE]
  INDEX` statement follows per surviving index, using the final table name.
- `explain` is side-effect free: the connection's tables, rows, indexes,
  `sqlite_master` and savepoints are unchanged, and no temporary table is
  created. `plan` itself is not mutated.
- Every `CommandError` that `apply` raises before its first statement (unknown
  index columns, colliding index names, unknown index rename, a named `CHECK`
  constraint referencing a dropped column, or an empty target column list) is
  raised by `explain` too, with nothing executed.
- Executing the returned statements in order on a fresh connection holding the
  same table must produce the same tables, rows and index definitions as
  `apply(plan)`, because they are the same statements.

## Errors

`explain` raises `sqlitebatch.CommandError` for the planning errors listed above
and no other exceptions; it never touches the database.

## Regression scope

`apply` keeps its behavior and ordering and still returns the `Plan`. Temporary
names, reflection, column/index planning, CHECK preservation, primary keys,
unique indexes and rollback semantics are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It compares the
statement tuple with a successful `apply`, checks that `explain` leaves the
database untouched and creates no temporary table, exercises a planning error,
and confirms manual execution of the reported statements matches `apply`.
