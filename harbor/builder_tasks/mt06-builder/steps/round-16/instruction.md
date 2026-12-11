# Round 16: Add CORS Vary origin

Allowed simple responses and successful preflight responses include `vary: Origin`. Requests from an unlisted origin must not gain a `vary` header from this middleware.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A simple request from a listed origin contains `(b'vary', b'Origin')`.
- A request from an unlisted origin contains no `vary` header.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
