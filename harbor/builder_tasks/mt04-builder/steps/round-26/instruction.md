# Round 26: Replace the response body

`set_body` replaces the payload and rejects non-bytes input.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set_body(b"ok") changes body
- set_body("text") raises TypeError

Errors and side effects:
Rejection leaves the previous body untouched.
