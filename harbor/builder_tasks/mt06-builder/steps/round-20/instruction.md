# Round 20: Avoid duplicate Vary origin

Allowed simple responses add `vary: Origin` only when no existing `vary` header already lists the `Origin` token (comma separated, case-insensitive). Other `vary` values are preserved and the origin token is still added when absent.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A downstream `vary: Origin` header stays a single header; no second `vary` is appended.
- A downstream `vary: Accept-Encoding` response gains `(b'vary', b'Origin')`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
