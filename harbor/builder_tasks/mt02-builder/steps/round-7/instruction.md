# Round 7: Reorder groups normalize into tuples

Add `check_reorder(known, groups)` returning a tuple of tuples. `None` and an empty iterable return `()`; list groups are normalized to tuples. A bare string group is not a group sequence and raises `TypeError`.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- check_reorder({"id", "name"}, (["name", "id"],)) == (("name", "id"),)
- check_reorder({"id"}, None) == ()

Errors and side effects:
A string passed as the outer groups or as one group raises TypeError.
