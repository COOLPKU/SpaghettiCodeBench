# Round 20: Copy a header collection

`Headers.copy` returns an independent collection with the same physical fields.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- mutating the copy leaves the original unchanged

Errors and side effects:
Spelling, order, and duplicates are preserved by the copy.
