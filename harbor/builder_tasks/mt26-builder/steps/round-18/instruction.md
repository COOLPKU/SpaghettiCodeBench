# Round 18: Collect chunks under a byte limit

Add `read_chunks(path, chunk_size=65536, *, max_bytes=None)` joining `iter_chunks` output. `None` means unlimited. A nonnegative `max_bytes` is enforced incrementally and exceeding it raises `ValueError` without returning partial data. Invalid limits raise `ValueError`; an empty file returns `b''`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_chunks('blob.bin', 2, max_bytes=6) == b'abcdef'`.
- `root.read_chunks('blob.bin', 2, max_bytes=5)` raises `ValueError`.

Errors and side effects:
No partial value is returned after the limit is exceeded; no writes.
