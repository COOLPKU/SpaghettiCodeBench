# Round 26: Insertion anchors must name an available column

Extend `add_column` so each supplied anchor must be a reflected column or an earlier added column; otherwise raise `CommandError` containing `unknown anchor`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- insert_after="missing" raises CommandError
- insert_after="id" remains valid.

Errors and side effects:
CommandError before DDL.
