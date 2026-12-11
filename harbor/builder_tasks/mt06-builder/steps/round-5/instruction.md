# Round 5: Skip additions for existing names

An `additions` entry is only appended when no response header (after removals, replacements and appends) already uses that name, compared case-insensitively. This avoids duplicate headers for names the application already set.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `additions=[('x-test', 'mid')]` leaves `[(b'x-test', b'server')]` unchanged.
- The same addition still adds `(b'x-test', b'mid')` when the response has no such header.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
