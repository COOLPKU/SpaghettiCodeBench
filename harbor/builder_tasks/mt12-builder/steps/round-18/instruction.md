# Round 18: Convert a model tree to plain containers

Add `fieldwire.asdict(instance)` returning a new dictionary that recursively converts nested dataclass values to dictionaries keyed by Python names, lists and tuples to new lists, and mappings to new dictionaries, while leaving scalar and other values unchanged. Reject a class or non-model with TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A parent of `Child(4, ['a'])` and `[Child(5, [])]` converts to `{'child': {'n': 4, 'tags': ['a']}, 'items': [{'n': 5, 'tags': []}]}`.
- Appending to a converted nested list does not change the original model.

Errors and side effects:
Every container in the result is new; scalars are reused. TypeError for class or non-model input.
