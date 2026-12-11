# Round 13: Apply wildcard quality

`encoding_quality` reports an explicit coding quality, otherwise the `*` quality, otherwise 0.0.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "*;q=0.4, gzip;q=0.9" gives br 0.4 and gzip 0.9
- no wildcard gives 0.0

Errors and side effects:
No identity default exists yet; a coding absent from a value without `*` has quality 0.0.
