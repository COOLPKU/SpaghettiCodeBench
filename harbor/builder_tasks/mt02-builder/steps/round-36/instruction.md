# Round 36: Queued indexes can be unique

Extend `create_index(plan, name, columns, *, unique=False, if_not_exists=False)`. A unique request emits `CREATE UNIQUE INDEX`, so duplicate values are rejected after the rebuild; existing uniqueness is still preserved.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A unique index on n rejects a second row with the same n.
- A reflected unique index stays unique.

Errors and side effects:
SQLite raises IntegrityError when the created index finds duplicates.
