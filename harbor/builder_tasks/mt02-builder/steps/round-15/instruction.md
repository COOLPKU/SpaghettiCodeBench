# Round 15: Added columns append and backfill their default

Add `add_column(plan, column)` with no anchoring yet. Added columns append after surviving columns. During copy, an added column with a declared SQL default is filled with that literal for existing rows; without a default it receives NULL. The rebuilt DDL also declares the default so later inserts use it.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Adding `visits INTEGER DEFAULT 0` gives existing rows 0.
- Adding `note TEXT` gives existing rows NULL.

Errors and side effects:
No new error; invalid names are checked in later rounds.
