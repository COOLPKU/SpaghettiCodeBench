# Round 8: Reorder rejects unknown columns

Extend `check_reorder` so any name absent from `known` raises `CommandError` containing `unknown columns`. Valid groups still normalize normally.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- check_reorder({"id"}, (("missing", "id"),)) raises CommandError
- check_reorder({"id"}, (("id",),)) == (("id",),)

Errors and side effects:
CommandError mentioning `unknown columns`.
