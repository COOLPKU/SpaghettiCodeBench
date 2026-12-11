# Round 24: insert_after places an added column

Extend `add_column(plan, column, *, insert_after=None)`. During target computation the added column is inserted immediately after the named result column; without an anchor it still appends.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Adding `score` with insert_after="id" yields `[id, score, name]`.
- Without an anchor the column appends.

Errors and side effects:
No new error yet; anchor validation follows.
