# Round 37: Prepare an identity response

`prepare` returns `(status, headers, body)` and records the exact byte length of the uncompressed payload.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 3-byte body gives Content-Length "3"
- the payload is returned unchanged

Errors and side effects:
Preparation is deterministic and does not mutate the payload.
