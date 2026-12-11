# Round 12: Disable malformed quality values

A q parameter that is empty, non-numeric, or outside 0.0-1.0 maps the coding quality to 0.0.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip;q=bad" gives {"gzip": 0.0}
- "deflate;q=2" gives {"deflate": 0.0}

Errors and side effects:
The rest of the entry, including the coding name, is still recorded.
