# Round 9: Reorder rejects repeated columns

Extend `check_reorder` to raise `CommandError` containing `repeats columns` when one group mentions the same name twice. Separate groups may mention the same column.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- check_reorder({"id"}, (("id", "id"),)) raises CommandError
- check_reorder({"id"}, (("id",), ("id",))) == (("id",), ("id",))

Errors and side effects:
CommandError mentioning `repeats columns`.
