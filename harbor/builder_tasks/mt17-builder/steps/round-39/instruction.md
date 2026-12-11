# Round 39: Unsupported target message

An unsupported annotation target raises ConversionError whose message names the target, so a caller can tell which annotation failed.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure(1, bytes) raises ConversionError with 'bytes' in the message

Errors and side effects:
The message contains the unsupported target representation and the caller path.
