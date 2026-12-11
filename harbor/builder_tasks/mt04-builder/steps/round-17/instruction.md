# Round 17: List accepted encodings

`accepted_encodings` returns supported coding names with positive quality in supported order.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "gzip;q=0, identity" gives ["identity"]
- empty value gives ["identity"]

Errors and side effects:
Zero-quality codings are omitted.
