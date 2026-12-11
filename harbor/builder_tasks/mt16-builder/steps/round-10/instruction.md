# Round 10: Immutable resolved values

Resolved values cannot be mutated through the public mapping.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- values mapping rejects assignment

Errors and side effects:
- TypeError from the read-only mapping.
