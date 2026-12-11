# Round 15: Derive a new configuration

with_overrides() returns a new Config and leaves the original unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- base 90, derived 72

Errors and side effects:
- No error; the original is not mutated.
