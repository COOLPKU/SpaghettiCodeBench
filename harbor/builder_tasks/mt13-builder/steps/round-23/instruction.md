# Round 23: Normalization before conversion

Add normalize=None, a callable applied to the raw value before type conversion. A non-callable normalize raises ValueError before request data is consulted; normalization ValueError or TypeError follow the invalid-value policy; defaults are never normalized.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- normalize=str.strip then type=int turns " 5 " into 5
- normalize=int on "x" returns the optional default

Errors and side effects:
Configuration errors are raised even for an absent parameter.
