# Round 16: Accept gzip helper

`accepts_gzip` reports whether gzip has a positive negotiated quality.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip;q=0.5" is accepted
- "gzip;q=0" is not

Errors and side effects:
The helper uses the same parser and quality rules as selection.
