# Round 10: Skip existing request header names

A `request_additions` pair is only appended when the incoming request headers do not already contain that lowercase name.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Incoming `[(b'x-trace', b'old')]` with `request_additions=[('X-Trace', 'new')]` reaches the app unchanged.
- Incoming `[(b'x-orig', b'1')]` with `request_additions=[('x-trace', 'new')]` gains `(b'x-trace', b'new')`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
