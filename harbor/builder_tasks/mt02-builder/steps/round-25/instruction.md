# Round 25: insert_before places an added column

Extend `add_column(plan, column, *, insert_before=None, insert_after=None)`. An `insert_before` anchor inserts the added column immediately before that result column; `insert_before` takes precedence if both are supplied at this round.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Adding `score` with insert_before="name" yields `[id, score, name]`.
- Both anchors in this round still place before.

Errors and side effects:
No new error yet.
