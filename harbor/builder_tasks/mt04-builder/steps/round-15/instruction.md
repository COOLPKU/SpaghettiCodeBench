# Round 15: Choose an encoding by quality

`choose_encoding` returns the supported coding with the highest positive quality, preferring the earlier supported coding on ties.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip;q=0.1, identity;q=0.9" gives identity
- equal qualities give gzip

Errors and side effects:
When no supported coding is acceptable the result is None.
