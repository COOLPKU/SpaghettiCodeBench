# Round 40: Enumerate leaf pointers deterministically

Add `fieldwire.pointer_paths(document)` returning a tuple of pointers to every leaf in depth-first mapping/array order. A leaf is any non-container value or an empty mapping or list. Escape `~` as `~0` and `/` as `~1` in member names. A scalar root yields `('',)`; non-string member names raise TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `{'a': {'b': 1, 'c': []}, 'items': [True, {'d': None}], 'empty': {}}` the result is `('/a/b', '/a/c', '/items/0', '/items/1/d', '/empty')`.
- A key containing `/` is emitted as `~1`, and a scalar document yields `('',)`.

Errors and side effects:
Output order follows document insertion and array order. Keys are escaped, never modified.
