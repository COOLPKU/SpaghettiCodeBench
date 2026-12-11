# Round 9: Hook failure path reporting

A wrapped hook failure keeps the caller position: structure(value, target, path=("row", 2)) produces ConversionError.path == ("row", 2) and the rendered message ends with the same position.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- error.path == ('row', 2)
- str(error).endswith(" @ $['row'][2]")

Errors and side effects:
Path parts appear in order, strings with quotes and indices bare.
