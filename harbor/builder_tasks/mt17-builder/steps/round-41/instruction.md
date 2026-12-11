# Round 41: Roundtrip set target

roundtrip also accepts a set annotation, returning the plain list form of the converted set.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).roundtrip([1, 1], set[int]) == [1]
- Converter(strict=False).roundtrip((1, 2), set[int]) == [1, 2]

Errors and side effects:
Structure failures still raise ConversionError before unstructure.
