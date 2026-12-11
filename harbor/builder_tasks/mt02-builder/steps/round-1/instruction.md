# Round 1: Bounded temporary table names for short sources

Implement `temp_table_name(source)`. It returns `"_sqlitebatch_tmp_" + source` when that is at most 50 characters and never returns more than 50 characters. A non-string or empty source raises `ValueError`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- temp_table_name("users") == "_sqlitebatch_tmp_users"
- len(temp_table_name("t" * 40)) == 50

Errors and side effects:
An empty or non-string source raises ValueError before any name is produced.
