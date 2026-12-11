# Round 40: Lenient boolean integer policy

Lenient integer conversion must not turn a boolean into 1 or 0: bool is not an integer, so Converter(strict=False).structure(True, int) raises ConversionError while other lenient coercions still work.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure(True, int) raises ConversionError
- Converter(strict=False).structure('2', int) == 2

Errors and side effects:
The failure names the boolean policy; strict int conversion already rejects bool.
