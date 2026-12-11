# Round 1: Add response headers

Add `HeadersMiddleware(app, additions=())` for HTTP scopes. Each `(name, value)` pair in `additions` is appended as a lowercase latin-1 header to the `http.response.start` message. With no additions the response headers are unchanged. Non-HTTP scopes are forwarded untouched.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `HeadersMiddleware(app, additions=[('X-Test', 'yes')])` turns an empty header list into `[(b'x-test', b'yes')]`.
- `HeadersMiddleware(app)` leaves the response start headers empty.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
