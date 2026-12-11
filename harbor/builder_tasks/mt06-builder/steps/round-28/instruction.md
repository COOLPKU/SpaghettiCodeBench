# Round 28: Pass through clients without gzip

Only requests whose `accept-encoding` header lists the `gzip` token (case-insensitive, comma separated) are compressed. Other requests are forwarded unchanged, including their original headers and single body message.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `accept-encoding: identity` forwards the app's start headers and body unchanged.
- `accept-encoding: deflate, gzip` is compressed.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
