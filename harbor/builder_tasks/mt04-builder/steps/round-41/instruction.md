# Round 41: Skip already encoded payloads

`prepare` leaves a payload alone when the response already declares a `Content-Encoding`.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a br-encoded body is not gzip-wrapped
- the existing Content-Encoding is preserved

Errors and side effects:
No second encoding is layered onto the payload.
