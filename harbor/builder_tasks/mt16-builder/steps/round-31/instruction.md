# Round 31: Accept symbolic wrapping modes

multi_line_output accepts symbolic mode names and integers; unknown names raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- symbolic name 3, integer 2, unknown raises

Errors and side effects:
- ValueError for an unknown symbolic name.
