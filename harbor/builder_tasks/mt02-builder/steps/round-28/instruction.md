# Round 28: Rebuild recreates existing indexes

Add `_reflect_indexes(connection, table)` and recreate every reflected plain-column index on the rebuilt table after the rename. Index names, column lists and uniqueness must survive the rebuild; automatic `sqlite_autoindex_` indexes are ignored.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `CREATE INDEX ix_n ON items (n)` still exists with column n after a no-op rebuild.
- Row sums are unchanged.

Errors and side effects:
Indexes over expression columns are skipped rather than guessed.
