# Round 24: Preserve content type while compressing

When compressing, non-length response headers such as `content-type` are preserved; only `content-length` is dropped because the encoded size changes.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `content-type: text/plain` survives compression while `content-length` is removed.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
