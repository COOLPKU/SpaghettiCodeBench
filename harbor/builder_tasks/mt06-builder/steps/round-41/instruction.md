# Round 41: Pass through non-HTTP exceptions

Non-HTTP scopes bypass exception conversion: the app is awaited directly and any exception propagates without emitting HTTP messages.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A `lifespan` scope whose app raises `ValueError` propagates and sends nothing.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
