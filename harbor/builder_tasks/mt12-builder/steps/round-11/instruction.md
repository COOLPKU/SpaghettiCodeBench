# Round 11: Read immediate values by encoded name

Add `fieldwire.asdict_encoded_shallow(instance)` returning a new dictionary keyed by encoded field names in declaration order, with original value identities preserved. Aliases come from metadata or a declared rename style. Reject a class or non-model with TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A camel-renamed model yields keys `itemId` and `quantity` in declaration order.
- A nested child value returned for `childValue` is the original child object.

Errors and side effects:
Only encoded keys appear; Python names are absent when they differ. TypeError for a class input.
