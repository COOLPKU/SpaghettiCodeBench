# Round 27: Produce deterministic gzip bytes

Compression must be deterministic: the gzip header modification time is zero, so identical bodies always produce identical bytes and the gzip mtime field reads 0.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Two runs over the same body emit equal bytes.
- `int.from_bytes(body[4:8], 'little') == 0`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
