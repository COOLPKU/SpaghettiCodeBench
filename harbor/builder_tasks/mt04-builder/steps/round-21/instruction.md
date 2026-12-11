# Round 21: Count physical header fields

`len(headers)` returns the number of physical field lines, counting duplicates separately.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two X-A lines give len == 2

Errors and side effects:
An empty collection has length zero.
