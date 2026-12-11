# Round 19: Rename column moves schema and values

Add `rename_column(plan, old_name, new_name)`. During target-column computation the reflected column is renamed, so the rebuilt table has the new name at the same position and the INSERT SELECT maps old values into it.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Renaming `name` to `label` yields columns `[id, label]` with the original values.
- Row order and other columns are unchanged.

Errors and side effects:
No new error yet; unknown names are diagnosed later.
