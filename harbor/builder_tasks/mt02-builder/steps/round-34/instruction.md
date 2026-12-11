# Round 34: if_not_exists preserves an existing index definition

Extend `create_index(plan, name, columns, *, if_not_exists=False)`. When a reflected or earlier queued index already uses the name and `if_not_exists` is true, the request is skipped and the existing definition wins.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- An existing ix_n on n plus create_index("ix_n", ["a"], if_not_exists=True) keeps n.
- The request does not replace the existing definition.

Errors and side effects:
No error in the if_not_exists path.
