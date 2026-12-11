# Round 29: Enforce request body limit

Add `BodyLimitMiddleware(app, limit)` and `BodyTooLarge`. Each `http.request` message body is measured; a chunk longer than `limit` raises `BodyTooLarge` before the app can use it.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A single 6-byte chunk with `limit=5` raises `BodyTooLarge`.
- The error message is `request body exceeds limit 5`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
