# Round 18: NOT NULL additions require a default

Extend `add_column`: when the added column is `not_null` and has no declared default, raise `CommandError` containing `requires a default`. A NOT NULL column with a default is accepted.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `Column("code", "TEXT", not_null=True)` raises CommandError
- `Column("code", "TEXT", not_null=True, default="'unknown'")` is accepted.

Errors and side effects:
CommandError before DDL; the existing table is untouched.
