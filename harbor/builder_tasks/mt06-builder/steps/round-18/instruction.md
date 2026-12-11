# Round 18: Allow credentialed CORS

When `credentials=True`, allowed simple responses and successful preflight responses include `access-control-allow-credentials: true`. When credentials are disabled the header is never added.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `credentials=True` adds `(b'access-control-allow-credentials', b'true')` to a simple response.
- The default configuration adds no `access-control-allow-credentials` header.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
