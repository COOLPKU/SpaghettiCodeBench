# Round 9: Add request headers

Add `request_additions=()`: before calling the downstream app for an HTTP scope, append each pair as a lowercase header to a copy of the scope headers. The caller's original scope dict and header list must not be mutated.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A scope with `[(b'x-orig', b'1')]` plus `request_additions=[('X-Trace', 'abc')]` reaches the app with `[(b'x-orig', b'1'), (b'x-trace', b'abc')]`.
- The original scope list still holds only `(b'x-orig', b'1')` after the call.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
