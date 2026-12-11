# Round 2: Remove response headers

Add `removals=()`: response headers whose name matches an entry case-insensitively are dropped before sending. Other headers keep their order and values.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `removals=['x-drop']` removes `(b'X-Drop', b'1')` and keeps `(b'x-keep', b'2')`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
