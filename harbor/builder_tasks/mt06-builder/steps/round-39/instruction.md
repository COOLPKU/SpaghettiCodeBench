# Round 39: Propagate unhandled exceptions

An exception with no exactly matching handler and no built-in conversion is re-raised unchanged; no response is synthesised. Handlers do not match subclasses of a registered type.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A `KeyError` propagates out of the middleware.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
