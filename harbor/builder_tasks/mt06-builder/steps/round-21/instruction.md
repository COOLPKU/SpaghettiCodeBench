# Round 21: Compress gzip responses

Add `GZipMiddleware(app, minimum_size=500, maximum_size=1000000)`. Response body messages are buffered until `more_body` is false; the final body is gzip-compressed, the response start is sent with `content-encoding: gzip`, and the compressed body is sent once with `more_body` false. Status codes are preserved.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A 1000-byte `b'x' * 1000` body is emitted compressed; `gzip.decompress(body)` returns the original bytes.
- The emitted response start keeps status 200 and includes `(b'content-encoding', b'gzip')`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
