# Round 12: Reflect declared columns through PRAGMA

Add `Column(name, type_name="", *, not_null=False, default=None, primary_key=False)` and `reflect_columns(connection, table)`. Reflection returns Columns in declared order with the PRAGMA type text, not-null flag, raw default SQL, primary-key flag, and `source_name` set to the declared name.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- [c.name for c in reflect_columns(conn, "items")] == ["id", "label", "score"]
- A column declared `TEXT NOT NULL DEFAULT 'x'` reflects not_null True and default "'x'".

Errors and side effects:
Reflecting a missing table returns an empty list; no exception is invented.
