# Round 36: Convert ValueError to 400

Add `ExceptionMiddleware(app, handlers=None)`. A `ValueError` raised before any response start is converted to status 400, body `b'bad request'`, and a matching `content-length` header.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A raising app yields status 400 and body `b'bad request'`.
- `content-length` equals the decimal length of `b'bad request'`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
