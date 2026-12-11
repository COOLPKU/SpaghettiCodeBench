# Round 23: Honor gzip minimum size

Bodies shorter than `minimum_size` are passed through uncompressed with their original headers. Bodies of exactly `minimum_size` bytes are compressed.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `minimum_size=100` leaves a 50-byte body uncompressed.
- A 100-byte body is compressed.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
