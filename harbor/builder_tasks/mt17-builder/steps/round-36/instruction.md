# Round 36: Roundtrip list target

Add roundtrip(value, target) that structures then unstructures, returning plain values; a typed list roundtrips to a list of converted items.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).roundtrip(["1", "2"], list[int]) == [1, 2]
- Converter(strict=False).roundtrip(1, int) == 1

Errors and side effects:
Structure failures raise ConversionError before any unstructure step runs.
