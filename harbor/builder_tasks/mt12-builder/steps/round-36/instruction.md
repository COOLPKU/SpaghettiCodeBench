# Round 36: Replace an existing pointer target immutably

Add `fieldwire.pointer_set(document, pointer, value)` returning a new document with the existing target replaced. Copy only mappings and lists along the path; untouched branches keep identity and the original document is not mutated. The pointer must be nonempty. Missing members, out-of-range indices, and malformed pointers keep the resolution error classes.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `pointer_set({'a': {'b': 1}, 'items': [...]}, '/a/b', 2)` returns a new document while the original still has `1`.
- An untouched sibling list keeps identity with the original.

Errors and side effects:
Containers along the path are copied; other branches are shared. Errors match `resolve_pointer`, with an empty pointer rejected by ValueError.
