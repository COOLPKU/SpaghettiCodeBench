# Round 38: Use exact exception handlers

The `handlers` mapping is keyed by exact exception type. A matching handler is called with the exception and must return `(status, body)`; it takes precedence over the built-in conversions.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `handlers={ValueError: lambda exc: (418, b'teapot')}` answers a `ValueError` with status 418 and body `b'teapot'`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
