# Round 5: Lenient scalar policy

Publish Converter(strict=False). Lenient conversion applies the primitive constructor: "2" becomes 2, "2.5" becomes 2.5 and 0 becomes False. A strict converter still rejects the same input.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure("2", int) == 2
- Converter(strict=False).structure("2.5", float) == 2.5
- Converter().structure('2', int) raises ConversionError

Errors and side effects:
Constructor failures are converted into ConversionError; strict instances are unaffected by other instances.
