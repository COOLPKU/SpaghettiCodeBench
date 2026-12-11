# Round 26: Set compressed content length

After compression, `content-length` reports the compressed byte length.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- The emitted `content-length` equals `len(sent_body)`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
