# Round 39: Dropping a CHECK-referenced column is rejected

Extend `_preserved_checks` so a named CHECK whose expression references a column absent from the final target columns raises `CommandError` containing `constraint` and the missing names, before any DDL. The original table and rows remain usable.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Dropping n under `CHECK (n > 0)` raises CommandError.
- PRAGMA table_info still lists n and data is intact.

Errors and side effects:
CommandError before CREATE TABLE.
