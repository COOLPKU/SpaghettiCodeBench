# Round 5: copy_from table name must match the target

Add `Table(name, schema=None)` and `validate_copy_from(table, schema, copy_from)`. When `copy_from` is supplied and its name differs from the target table, `Plan` raises `CommandError` containing `copy_from table name` before reflection or DDL.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Plan(conn, "target", copy_from=Table("source")) raises CommandError
- Table("target") is accepted.

Errors and side effects:
CommandError with message `copy_from table name must match the target table`.
