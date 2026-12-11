# Round 13: Export portable collections

to_dict() converts tuples to lists so the result is JSON-compatible.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- skip tuple exports as ['b', 'a']

Errors and side effects:
- No error; the export is JSON-serializable.
