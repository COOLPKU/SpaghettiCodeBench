# Round 35: Reject declared oversized content length

If the HTTP request scope declares a numeric `content-length` header larger than `limit`, `BodyTooLarge` is raised before the downstream app is called and before any body message is read.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `content-length: 100` with `limit=10` raises `BodyTooLarge` and the app is never called.
- A missing or non-numeric `content-length` header leaves the streaming count in charge.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
