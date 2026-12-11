# Round 22: Dropping an unknown column is diagnosed

Extend `drop_column` to raise `CommandError` containing `unknown column` when the name is not a reflected source column, before anything is queued.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- drop_column(plan, "missing") raises CommandError
- A known name still queues normally.

Errors and side effects:
CommandError instead of a KeyError or silent no-op.
