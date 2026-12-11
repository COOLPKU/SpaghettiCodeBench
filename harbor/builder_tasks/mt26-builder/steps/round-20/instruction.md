# Round 20: Read a prefix with optional exact length

Add `read_prefix(path, length, *, exact=False)` returning up to `length` bytes from offset zero. Validate `length` as a nonnegative non-bool integer. With `exact=True`, fewer than `length` available bytes raises `EOFError`; otherwise the short prefix is returned.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_prefix('blob.bin', 4) == b'abcd'`.
- `root.read_prefix('blob.bin', 99, exact=True)` raises `EOFError`.

Errors and side effects:
Read-only; no more than `length` bytes are read.
