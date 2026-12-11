# Round 19: Replace duplicate simple allow-origin

If the downstream response already contains `access-control-allow-origin`, the middleware replaces it so the response carries exactly one such header with the request origin.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A downstream `(b'access-control-allow-origin', b'*')` plus a listed origin yields exactly one `access-control-allow-origin` equal to the request origin.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
