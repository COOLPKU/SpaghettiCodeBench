# Round 14: Reconstruct from a mapping

Config.from_mapping() normalizes a portable mapping and marks each key as explicit.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Config.from_mapping({'line_length': 88})

Errors and side effects:
- ValueError for invalid or unknown mappings.
