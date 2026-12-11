# Round 17: Added columns cannot shadow existing columns

Extend `add_column` to raise `CommandError` containing `already exists` when the requested name is a reflected source column, checked before the duplicate-addition check.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Adding `name` to a table that already has `name` raises CommandError
- The error mentions `already exists`.

Errors and side effects:
CommandError before DDL.
