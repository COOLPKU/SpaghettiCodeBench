# Round 22: Reject oversized response bodies

If the buffered response body is longer than `maximum_size`, raise `ValueError('response body exceeds maximum_size')` before any response start or body message is sent.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `GZipMiddleware(app, maximum_size=100)` raises `ValueError` for a 200-byte body.
- No message is sent when the limit is exceeded.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
