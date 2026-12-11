# Round 32: Iterable input for sequence targets

Publish generic iterable input for list, set and tuple targets: a finite iterator is materialized once and converted.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure(iter([1, 2]), list[int]) == [1, 2]
- Converter().structure(iter([1, 2]), tuple[int, ...]) == (1, 2)
- Converter().structure(3, list[int]) raises ConversionError

Errors and side effects:
Non-iterable input raises ConversionError; a mapping is never iterated as a sequence.
