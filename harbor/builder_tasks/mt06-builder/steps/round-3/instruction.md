# Round 3: Replace response header values

Add `replacements=()`: for each configured pair, every existing response header with that name is dropped and exactly one lowercase header with the new value is appended. Names with no existing header are left untouched (no header is created).

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `replacements=[('x-version', '2')]` turns `[(b'X-Version', b'1')]` into `[(b'x-version', b'2')]`.
- The same configuration leaves `[(b'x-other', b'1')]` unchanged.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
