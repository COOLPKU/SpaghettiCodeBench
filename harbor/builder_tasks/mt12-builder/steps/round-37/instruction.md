# Round 37: Insert or add a pointer target

Add `fieldwire.pointer_add(document, pointer, value)` returning a new document. For an object member, add or replace the key. For an array, insert before the addressed index (an index equal to the length appends) and accept `-` as an append token. The root pointer is invalid. Preserve all untouched values by identity.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `pointer_add({'items': [1, 2]}, '/items/1', 9)['items'] == [1, 9, 2]`.
- `pointer_add({'items': [1, 2]}, '/items/-', 3)['items'] == [1, 2, 3]`; `'/meta/new'` adds a member.

Errors and side effects:
The source document is unchanged. An out-of-range list index raises IndexError and an empty pointer raises ValueError.
