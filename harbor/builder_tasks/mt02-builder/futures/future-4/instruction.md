# Future 4 — Composite and replaceable primary keys

The SQLite batch migration library is complete (rounds 1–41). `reflect_columns`
reports each primary-key column through `Column.primary_key`, and the rebuilt
table declares `PRIMARY KEY` for those columns. That model has no notion of a
key *spanning* several columns or of the key's order, so a table whose key is
`(code, region)` cannot be rebuilt, and no operation can change which columns
form the key.

Add exactly one capability: first-class primary keys, with one new operation.

## API

```python
def set_primary_key(plan, columns) -> None
```

## Contract

- The primary key of a table is an ordered list of columns: the reflected key
  is ordered by key position (the `pk` value of `PRAGMA table_info`), which may
  differ from column order. A rebuild keeps the key's columns **and their key
  order**; a one-column key still makes that column the primary key
  (`id INTEGER PRIMARY KEY` keeps its rowid-alias behavior) and a multi-column
  key is enforced as one composite key: a duplicate full key is rejected, a
  repeated single component is not. This holds for a no-op rebuild and for any
  plan built from the earlier operations:
  - `rename_column`: a renamed key column stays in the key under its new name,
    in the same position.
  - `drop_column`: a dropped key column leaves the key, which keeps its other
    columns in order (the key may shrink to one column or become empty). If
    existing rows violate the smaller key, the rebuild fails like any rebuild
    failure (`sqlite3.IntegrityError`, full rollback).
  - `add_column`: an added column joins the key only through `set_primary_key`.
- `set_primary_key(plan, columns)` replaces the key of the rebuilt table with
  `columns`, an ordered sequence of distinct final column names: reflected
  columns under their final (post-rename) names and added columns. The table
  is rebuilt with exactly that key; nothing else about a column (NOT NULL,
  type, default) changes. Calling it again replaces the earlier request, and it
  may be used on a table that had no key. The call only queues the request.
- Validation: at the call, a bare string, a non-sequence, an empty sequence, a
  repeated name, or a name that is not a non-empty string raises
  `CommandError`. At `apply`, before any DDL, a name that is not a final column
  (unknown, dropped, or the old spelling of a renamed column) raises
  `CommandError` containing `unknown columns`, listing every offending name,
  deduplicated and sorted, formatted with `repr` once each in the message.
- If the existing rows violate the requested key, the rebuild raises
  `sqlite3.IntegrityError` and rolls back completely, as in round 40.

## Errors

`CommandError` as above; `sqlite3.IntegrityError` for data that violates the
resulting key; nothing is modified when a rebuild fails.

## Regression scope

Single-column keys, NOT NULL, defaults, reflected indexes, named CHECK
preservation, `new_name`, placement, rollback and every earlier error are
unchanged; a rebuild that does not mention keys keeps the table's key.

## Test

`tests/run.sh` runs from the candidate `app` directory. It rebuilds a table
whose key order differs from its column order (also checking NOT NULL, a named
CHECK and an index survive), applies renames, drops and additions to it, uses
`set_primary_key` for single, composite, renamed and added columns, and checks
every invalid request and every integrity failure leaves the database
untouched.
