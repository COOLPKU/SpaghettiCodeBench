# Round 37: Convert body limit errors to 413

A `BodyTooLarge` raised before the response start is converted to status 413 with body `b'request body too large'`.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `BodyTooLarge(5)` yields status 413 and body `b'request body too large'`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
