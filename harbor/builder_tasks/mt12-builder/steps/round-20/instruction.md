# Round 20: Read a nested value by dotted field path

Add `fieldwire.get_path(instance, path)` accepting nonempty dot-separated Python field names and traversing actual dataclass instances. Return the original field value without copying or serializing it. Raise KeyError for an unknown field, TypeError when an intermediate value is not a dataclass instance, and ValueError for an empty path or an empty segment.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `Outer(Inner(['a']), 2)`, `get_path(obj, 'child.names')` returns the exact list object and `get_path(obj, 'count')` returns `2`.
- `get_path(obj, 'count.x')` raises TypeError; `'child..names'` raises ValueError.

Errors and side effects:
Values are returned by identity. Unknown names raise KeyError; scalar intermediates raise TypeError; empty/malformed paths raise ValueError.
