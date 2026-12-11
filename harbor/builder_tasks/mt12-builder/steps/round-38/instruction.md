# Round 38: Remove a pointer target immutably

Add `fieldwire.pointer_remove(document, pointer)` returning a new document without the target. An object key must exist (KeyError otherwise); an array index must be in range (IndexError otherwise). Removing the root is invalid. The original document and untouched branches stay intact.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `pointer_remove({'a': {'b': 1, 'c': 2}, 'items': [1, 2]}, '/a/b')` keeps only `c` and the array.
- `pointer_remove(..., '/items/0')['items'] == [2]`.

Errors and side effects:
The source document is not mutated. Missing keys and out-of-range indices raise the resolution error classes; an empty pointer raises ValueError.
