# Round 10: Read immediate values by Python name

Add `fieldwire.asdict_shallow(instance)`. Return a new declaration-ordered dictionary mapping Python field names to their original attribute values. Do not recurse into or copy nested dataclasses, lists, or other mutable values. Reject a class or non-model with TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A parent holding a nested model and a list returns those exact objects, not copies.
- Replacing a key in the returned dict does not affect a fresh call.

Errors and side effects:
Class inputs and non-models raise TypeError. Nested values keep identity.
