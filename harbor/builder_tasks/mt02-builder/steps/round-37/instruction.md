# Round 37: new_name renames the rebuilt table

Extend `Plan(..., new_name=None)`. A non-empty new_name becomes `final_name`; the rebuilt table is renamed to it, the original table is gone, and indexes are created against the new table name. An empty or non-string new_name raises `CommandError`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- new_name="renamed" leaves only `renamed` with the original rows.
- ix_n still exists on `renamed`.

Errors and side effects:
CommandError for an empty or non-string destination before DDL.
