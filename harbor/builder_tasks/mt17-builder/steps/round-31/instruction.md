# Round 31: Set target from tuple input

A set target also accepts a finite tuple and deduplicates the converted values.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure((1, 1), set[int]) == {1}
- Converter().structure((), set[int]) == set()

Errors and side effects:
No error for the empty tuple; the result is always a set.
