# Round 2: Boolean target exactness

Publish the bool target: structure(True, bool) returns True and structure(1, bool) raises ConversionError, so an integer is never accepted where a boolean is declared.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure(True, bool) is True
- Converter().structure(1, bool) raises ConversionError

Errors and side effects:
Any non-bool input for a bool target raises ConversionError under strict policy.
