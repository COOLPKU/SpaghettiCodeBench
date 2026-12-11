# Round 8: Preserve wire order in items

`items` returns physical `(name, value)` pairs in wire order with their original spelling.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- x-A: 1 and B: 2 give [("x-A", "1"), ("B", "2")]
- duplicates stay separate

Errors and side effects:
No merging, sorting, or name normalization occurs.
