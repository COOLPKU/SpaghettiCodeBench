# Round 6: copy_from schema must match the target

Replace `validate_copy_from` so a supplied copy_from table must also use the target schema. A differing schema raises `CommandError` containing `copy_from table schema`; `None` matches `None`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Plan(conn, "target", copy_from=Table("target", schema="other")) raises CommandError
- Table("target", schema=None) is accepted.

Errors and side effects:
CommandError with message `copy_from table schema must match the target table`.
