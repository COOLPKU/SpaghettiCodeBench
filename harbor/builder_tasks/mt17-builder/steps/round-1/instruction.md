# Round 1: Strict integer conversion

Add ConvertLite Converter() with structure(value, int) under an initial strict policy that is the default. An exact int is returned unchanged; every other value raises ConversionError.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure(3, int) == 3
- Converter().structure('3', int) raises ConversionError
- Converter().strict is True

Errors and side effects:
Mismatched input raises ConversionError, a ValueError subclass; the input is never mutated.
