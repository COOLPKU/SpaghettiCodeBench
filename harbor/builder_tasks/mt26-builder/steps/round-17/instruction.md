# Round 17: Stream bounded byte chunks

Add lazy `iter_chunks(path, chunk_size=65536)` yielding raw chunks no larger than `chunk_size` until EOF. A non-integer, boolean, zero, or negative `chunk_size` raises `ValueError` when iteration begins. Empty files yield nothing.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.iter_chunks('blob.bin', 2)) == [b'ab', b'cd', b'ef']`.
- `list(root.iter_chunks('blob.bin', 0))` raises `ValueError`.

Errors and side effects:
The binary stream is closed on exhaustion or generator close; the file is not modified.
