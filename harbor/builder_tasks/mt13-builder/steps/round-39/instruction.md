# Round 39: Bounds and validators

Add minimum=None, maximum=None and validate=None to scalar extraction (and validate to list extraction): bounds are inclusive and checked after conversion and choices; validate sees the converted value or list and a falsey result or ValueError or TypeError follows the invalid-value policy. Configuration errors (minimum above maximum, non-callable validate) raise ValueError before reading data.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- n=5 with minimum=1 and maximum=10 returns 5
- a falsey validator returns the optional default

Errors and side effects:
Configuration errors are raised even when the parameter is absent; defaults are not validated.
