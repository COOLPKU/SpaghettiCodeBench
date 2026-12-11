# Round 13: Variable tuple target

Publish tuple[T, ...]: all elements use T and the result is an immutable tuple.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([1, 2], tuple[int, ...]) == (1, 2)
- Converter().structure(['1'], tuple[int, ...]) raises ConversionError

Errors and side effects:
Element failures raise ConversionError; the result type is tuple.
