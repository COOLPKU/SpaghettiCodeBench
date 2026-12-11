# Round 30: Parse collection strings

Comma and newline separated strings become trimmed, nonempty tuples.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 'alpha, beta\n gamma' becomes a 3-tuple

Errors and side effects:
- No error; blank items are dropped.
