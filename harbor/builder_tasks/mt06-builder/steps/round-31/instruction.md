# Round 31: Count multiple request chunks

Received body bytes accumulate across `http.request` messages; the middleware raises when the running total exceeds the limit.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Chunks `b'12'` and `b'345'` with `limit=4` raise on the second read.
- Chunks `b'12'` and `b'34'` with `limit=4` are both forwarded.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
