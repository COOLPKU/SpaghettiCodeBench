# Round 6: Sort response headers

The final response header list is sorted by lowercased name, using a stable sort so equal names keep their relative order.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Headers `z-last`, `a-first`, `m-mid` are emitted as `a-first`, `m-mid`, `z-last`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
