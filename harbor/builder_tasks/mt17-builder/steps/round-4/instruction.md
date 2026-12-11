# Round 4: String target identity

Publish the str target: an exact string is returned unchanged and any non-str value raises ConversionError.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure('ok', str) == 'ok'
- Converter().structure(2, str) raises ConversionError

Errors and side effects:
Numbers and containers are rejected for a str target rather than stringified.
