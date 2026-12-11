# Round 14: No-op rebuild preserves schema and rows

Add `apply(plan)`: create the temporary table from the plan's target columns, copy every source row into it, drop the original table, rename the temporary table to `final_name`, and return the plan. A rebuild with no mutations preserves column order, types, values (including NULL), and leaves exactly one table.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A two-row items table rebuilds with identical `(id, label)` rows.
- Only `items` remains in sqlite_master; the temporary table is gone.

Errors and side effects:
A target with no columns raises CommandError before DDL.
