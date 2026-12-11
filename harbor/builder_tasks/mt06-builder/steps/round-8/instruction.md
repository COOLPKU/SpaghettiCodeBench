# Round 8: Drop invalid response header names

Response headers with an empty name, or a name containing a byte outside the visible ASCII range 33-126 (for example a space), are removed from the final list.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `(b'', b'a')` and `(b'bad name', b'b')` are dropped while `(b'good-name', b'c')` and `(b'tick:ok', b'd')` survive.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
