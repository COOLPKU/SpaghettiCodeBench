# Round 30: Queued indexes must reference result columns

Extend index planning so every queued index column must exist in the final target columns; otherwise raise `CommandError` containing `unknown columns` before any DDL, listing sorted unique names.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- create_index(plan, "ix_bad", ["missing"]) then apply raises CommandError
- The source table and rows are untouched.

Errors and side effects:
CommandError before CREATE TABLE.
