# Round 4: Append duplicate response headers

Add `append=()`: each configured pair is appended after the existing headers without removing same-named headers, so duplicates are preserved in order.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `append=[('x-tag', 'b')]` turns `[(b'x-tag', b'a')]` into `[(b'x-tag', b'a'), (b'x-tag', b'b')]`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
