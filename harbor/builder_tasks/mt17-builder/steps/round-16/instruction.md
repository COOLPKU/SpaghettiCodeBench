# Round 16: Dictionary key error path

A failing dictionary key reports the raw input key as the final path part, so the offending entry is identifiable.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure({'bad': '1'}, dict[int, int]) raises ConversionError with error.path == ('bad',)

Errors and side effects:
The path part is the unconverted key.
