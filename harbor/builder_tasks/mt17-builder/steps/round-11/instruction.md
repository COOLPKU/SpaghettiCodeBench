# Round 11: List target from tuple input

A list target also accepts a finite tuple and returns a list, including the empty tuple, while non-sequences stay rejected.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure((1, 2), list[int]) == [1, 2]
- Converter().structure((), list[int]) == []
- Converter().structure(3, list[int]) raises ConversionError

Errors and side effects:
Scalar input raises ConversionError; the tuple input is not converted in place.
