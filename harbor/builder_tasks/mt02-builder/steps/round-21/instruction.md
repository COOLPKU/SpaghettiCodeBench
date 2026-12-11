# Round 21: Drop column removes schema and values

Add `drop_column(plan, name)`. The named reflected column is omitted from the target schema and from the INSERT SELECT, while all other columns and rows survive.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Dropping `name` from `(id, name, n)` yields `[id, n]` with the same ids and n values.
- The temporary table is not left behind.

Errors and side effects:
No new error yet; unknown names are diagnosed later.
