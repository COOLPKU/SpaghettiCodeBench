# Round 7: Trim response header values

Every response header value is stripped of surrounding ASCII whitespace after all shaping rules run.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `[(b'x-pad', b'  value  ')]` becomes `[(b'x-pad', b'value')]`.
- `additions=[('x-pad', ' yes ')]` adds `(b'x-pad', b'yes')`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
