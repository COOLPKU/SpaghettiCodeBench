# Round 33: Validate the body limit

Construction requires a positive integer `limit`. Booleans, non-integers and values below 1 raise `ValueError('limit must be a positive integer')`.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `limit=0` raises `ValueError`.
- `limit='3'` and `limit=True` raise `ValueError`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
