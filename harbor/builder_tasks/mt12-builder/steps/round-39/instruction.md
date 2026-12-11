# Round 39: Check pointer existence without raising

Add `fieldwire.pointer_exists(document, pointer)` returning True when `resolve_pointer` succeeds and False for missing members, out-of-range indices, malformed/external pointer text, non-string pointers, and traversal into scalars. The empty pointer resolves to the document and therefore exists.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `pointer_exists({'a': {'b': 1}, 'items': [1]}, '/a/b') is True` and the empty pointer is True.
- `'/a/c'`, `'/items/2'`, `'not-a-pointer'`, and `'/a~2b'` are False.

Errors and side effects:
No exception escapes for the documented failure classes; the document is not modified.
