# Round 35: Colliding index definitions are rejected

Extend index planning so a queued request whose name is already present without `if_not_exists` raises `CommandError` containing `already in use` before DDL. The source table, rows and index remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- An existing ix_n on n plus create_index("ix_n", ["a"]) raises CommandError on apply.
- ix_n still indexes n.

Errors and side effects:
CommandError before CREATE TABLE.
