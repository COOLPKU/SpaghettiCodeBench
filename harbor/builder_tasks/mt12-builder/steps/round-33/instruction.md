# Round 33: Resolve object pointers in a document

Add `fieldwire.resolve_pointer(document, pointer)`. An empty pointer returns the document itself. A nonempty pointer must start with `/`; each segment addresses an object member. Return the original referenced value without copying it. Raise KeyError for a missing member, ValueError for a malformed pointer, and TypeError for a non-string pointer or traversal into a non-container value.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `resolve_pointer({'a': {'b': 2}}, '/a/b') == 2` and the empty pointer returns the same document object.
- `resolve_pointer(document, '/a/missing')` raises KeyError and `'a/b'` raises ValueError.

Errors and side effects:
The document is not modified. Array segments are not yet supported and raise TypeError when reached.
