# Round 12: Answer CORS preflight

An OPTIONS request carrying `access-control-request-method` is answered by the middleware itself: the downstream app is not called. A preflight with a listed origin answers 204 with `content-length: 0`, `access-control-allow-origin`, `access-control-allow-methods` (configured methods uppercased, joined by `, `) and an empty body. The requested method and requested headers are not validated yet.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `methods=['GET', 'POST']` answers a `GET` preflight with `(b'access-control-allow-methods', b'GET, POST')`.
- The wrapped app is never awaited for a preflight request.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
