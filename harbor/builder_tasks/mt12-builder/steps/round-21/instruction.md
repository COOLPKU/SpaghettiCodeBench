# Round 21: Replace a nested value without mutating the original

Add `fieldwire.replace_path(instance, path, value)`. For a nonempty dotted Python field path, rebuild copies from the leaf outward with `dataclasses.replace`, including for frozen models, and return the new root. The original model and untouched branches keep their identity. Raise KeyError for an unknown field, TypeError for a scalar intermediate, and ValueError for an empty or malformed path.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Replacing `child.names` on `Outer(Inner(['a']), 2)` yields `Outer(Inner(['b']), 2)`, leaves the original unchanged, and returns a new child.
- The same operation works on a frozen dataclass.

Errors and side effects:
No original instance or intermediate object is mutated. Errors match `get_path`.
