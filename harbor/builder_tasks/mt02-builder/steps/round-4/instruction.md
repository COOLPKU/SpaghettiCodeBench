# Round 4: Plan construction validates its generated temporary name

Add `Plan(connection, table)` with attributes `connection`, `table`, `final_name`, `temp_name`, `source_columns`, `reorder`, `additions`, `renames`, `drops`, `create_indexes`, `drop_indexes`, `rename_indexes`. Construction computes `temp_name` through `temp_table_name` and `validate_temp_name`, so an invalid generated name raises `CommandError` before any DDL.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Plan(conn, "users").temp_name == "_sqlitebatch_tmp_users"
- A patched temp_table_name returning "users" makes Plan raise CommandError.

Errors and side effects:
Invalid generated names raise CommandError; no SQL is executed.
