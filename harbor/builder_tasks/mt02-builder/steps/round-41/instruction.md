# Round 41: Primary keys and NOT NULL survive the rebuild

Extend column DDL to include `PRIMARY KEY` for reflected primary-key columns. After a no-op rebuild, primary-key uniqueness and NOT NULL constraints still reject invalid inserts and existing key values are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Rebuilt `id INTEGER PRIMARY KEY` rejects a duplicate id.
- A rebuilt `code TEXT NOT NULL` rejects NULL.

Errors and side effects:
SQLite raises IntegrityError for violations after rebuild.
