# Round 34: Treat missing body bytes as empty

An `http.request` message without a `body` key contributes zero bytes and is forwarded unchanged instead of raising `KeyError`.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `{'type': 'http.request'}` is returned to the app unchanged.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
