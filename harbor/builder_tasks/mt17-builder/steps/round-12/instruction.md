# Round 12: Set target

Publish set[T]: elements are converted then collected into a set, so duplicate converted values collapse and the result is a set.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([1, 1], set[int]) == {1}
- Converter().structure([1, 'x'], set[int]) raises ConversionError

Errors and side effects:
Element failures raise ConversionError; a set is returned rather than a list.
