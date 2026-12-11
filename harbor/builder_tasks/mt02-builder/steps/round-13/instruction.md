# Round 13: Plan reflects columns and validates reorder groups

Replace `Plan` to store `reflect_columns(connection, table)` in `source_columns` and normalize/validate `reorder` through `check_reorder`. Construction still performs no DDL; unknown reorder names raise `CommandError` from the constructor.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Plan(conn, "items").source_columns names == ["id", "name"]
- Plan(conn, "items", reorder=(("missing",),)) raises CommandError

Errors and side effects:
CommandError for invalid reorder groups; no table is modified.
