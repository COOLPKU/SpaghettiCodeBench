# Round 29: Set a response header

`Response.set_header` replaces matching metadata through the header collection.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set_header("X-A", "v") is visible case-insensitively

Errors and side effects:
Invalid names or values raise ValueError before any change.
