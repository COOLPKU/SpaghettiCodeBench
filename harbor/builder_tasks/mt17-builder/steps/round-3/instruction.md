# Round 3: Float target and widening

Publish the float target: 1.5 stays 1.5, an int widens to a float, and a string raises ConversionError under strict policy.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure(1.5, float) == 1.5
- Converter().structure(2, float) == 2.0
- Converter().structure('2.0', float) raises ConversionError

Errors and side effects:
Inputs that are neither float nor int raise ConversionError for a float target.
