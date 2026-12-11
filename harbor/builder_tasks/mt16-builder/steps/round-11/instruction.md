# Round 11: Immutable provenance

Provenance cannot be mutated by callers.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- provenance mapping rejects assignment

Errors and side effects:
- TypeError from the read-only mapping.
