# Round 13: Reject disallowed preflight method

A preflight whose requested method is not configured answers 400 with an empty body and no `access-control-allow-methods` header. The requested method is compared case-insensitively.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `methods=['GET']` rejects a `DELETE` preflight with status 400.
- A lowercase `get` preflight is accepted with status 204.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
