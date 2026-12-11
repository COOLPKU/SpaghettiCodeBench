# Round 23: Renaming an unknown column is diagnosed

Extend `rename_column` to raise `CommandError` containing `unknown column` when `old_name` is not a reflected source column, checked before collision handling.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- rename_column(plan, "missing", "other") raises CommandError
- A known source still renames.

Errors and side effects:
CommandError instead of a KeyError or silent no-op.
