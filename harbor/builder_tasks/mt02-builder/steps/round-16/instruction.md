# Round 16: Duplicate added columns are rejected

Extend `add_column` to raise `CommandError` containing `already added` when the plan already contains an addition with the same name.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Two `extra` additions raise CommandError('... already added ...')
- The first addition remains the only queued one.

Errors and side effects:
CommandError before any SQL is executed.
