# Round 6: Lossless integer guarantee

Integer conversion never truncates silently: with strict=False, structure(2.0, int) == 2 succeeds while structure(2.5, int) raises ConversionError. Under strict policy both float inputs raise ConversionError.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure(2.0, int) == 2
- Converter(strict=False).structure(2.5, int) raises ConversionError
- Converter().structure(2.0, int) raises ConversionError

Errors and side effects:
A float whose int() result differs from the original raises ConversionError instead of rounding.
