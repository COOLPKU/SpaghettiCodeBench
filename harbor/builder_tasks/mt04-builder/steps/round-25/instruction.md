# Round 25: Create response metadata

`Response` holds a validated status, a header collection, and bytes body, defaulting to 200, empty headers, and b"".

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response() has status 200 and empty body
- Response(204, body=b"x") is valid

Errors and side effects:
An invalid status raises ValueError and a non-bytes body raises TypeError.
