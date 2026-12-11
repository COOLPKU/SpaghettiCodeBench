# Round 25: Skip already encoded responses

If the downstream response already declares a `content-encoding`, the middleware does not compress; the buffered body and headers are forwarded unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A response with `content-encoding: br` keeps only `(b'content-encoding', b'br')` and its original body.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
