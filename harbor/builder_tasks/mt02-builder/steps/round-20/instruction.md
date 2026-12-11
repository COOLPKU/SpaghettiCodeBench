# Round 20: Rename collisions are rejected

Extend `rename_column` to raise `CommandError` containing `already in use` when the destination equals a different surviving source column, an added column, or an earlier rename target. Renaming a column to its own current name remains valid.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Renaming `name` to `id` raises CommandError
- Renaming `name` to `name` succeeds.

Errors and side effects:
CommandError before DDL.
