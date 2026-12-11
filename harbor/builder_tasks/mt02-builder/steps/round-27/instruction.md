# Round 27: Conflicting insertion anchors are rejected

Extend `add_column` so supplying both `insert_before` and `insert_after` raises `CommandError` containing `conflicting placement` before anchor existence checks.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- insert_before="name" with insert_after="id" raises CommandError
- Supplying only one anchor stays valid.

Errors and side effects:
CommandError before DDL.
