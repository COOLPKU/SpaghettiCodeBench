# Round 16: Validate derived overrides

with_overrides() rejects unknown field names with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with_overrides(typo=1) raises ValueError

Errors and side effects:
- ValueError names the unsupported field.
