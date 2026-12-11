# Round 33: rename_index renames an index during rebuild

Add `rename_index(plan, old_name, new_name)`. During index planning a reflected or queued index with the old name is emitted under the new name, preserving its columns and uniqueness. A missing old name raises `CommandError` containing `unknown index`; an empty new name raises `CommandError`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Renaming ix_old to ix_renamed keeps the unique index on n.
- An empty new name raises CommandError.

Errors and side effects:
CommandError for unknown old names and empty new names before DDL.
