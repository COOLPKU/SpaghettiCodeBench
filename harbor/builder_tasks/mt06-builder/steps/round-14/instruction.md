# Round 14: Echo requested preflight headers

A successful preflight that carries `access-control-request-headers` returns `access-control-allow-headers` with the configured `headers` names joined by `, `. A preflight without requested headers returns no `access-control-allow-headers` header. Requested header names are not validated yet.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Configured `headers=['X-Token']` returns `(b'access-control-allow-headers', b'x-token')` for a request with `X-Token`.
- A preflight without `access-control-request-headers` returns 204 without that header.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
