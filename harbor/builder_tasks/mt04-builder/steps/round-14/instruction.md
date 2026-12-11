# Round 14: Default identity quality

`encoding_quality` treats `identity` as acceptable with quality 1.0 when the value never mentions it.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip" gives identity 1.0
- "identity;q=0.2" gives 0.2

Errors and side effects:
An explicit identity quality still wins over the default.
