# Round 15: Dictionary target

Publish dict[K, V]: keys are converted with K and values with V into a new dict, for example {"1": "2"} becoming {1: 2} under lenient policy.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure({"1": "2"}, dict[int, int]) == {1: 2}
- Converter().structure({"1": 2}, dict[int, int]) raises ConversionError

Errors and side effects:
Key or value failures raise ConversionError; the input mapping is not mutated.
