# Round 40: Failed rebuilds roll back completely

Wrap the rebuild DDL and index creation in a `SAVEPOINT sqlitebatch` / `ROLLBACK TO` / `RELEASE` transaction. Any failure after the temporary table is created restores the original table, rows, indexes and any colliding table, and leaves no temporary table.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Renaming onto an existing table raises sqlite3.OperationalError and both tables keep their rows.
- A unique index over duplicate values raises IntegrityError and the source table has no index and unchanged rows.

Errors and side effects:
The original exception propagates after rollback; no partial rebuild survives.
