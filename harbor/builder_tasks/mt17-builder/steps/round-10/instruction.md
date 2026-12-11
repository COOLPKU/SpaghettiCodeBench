# Round 10: List target from list input

Publish list[T] for list input: every element is converted with T and a new list is returned in encounter order.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([1, 2], list[int]) == [1, 2]
- Converter().structure(['1'], list[int]) raises ConversionError
- Converter(strict=False).structure(["1", "2"], list[int]) == [1, 2]

Errors and side effects:
An element failure raises ConversionError; the source list is not mutated.
