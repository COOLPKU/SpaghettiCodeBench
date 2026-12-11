# Round 15: Reject unknown preflight headers

Every name in `access-control-request-headers` must be configured in `headers` (case-insensitive) or the preflight answers 400 with an empty body and no allow-origin header. Absent or empty requested headers remain allowed.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Configured `headers=['X-Token']` rejects a request for `x-other` with status 400.
- A preflight with an empty request-headers value returns 204.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
