# Round 40: Propagate after response start

If the downstream app already sent `http.response.start`, an exception is re-raised instead of producing a second response.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- An app that starts a 200 response and then raises `ValueError` propagates the error.
- Exactly one `http.response.start` message reaches the client.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
