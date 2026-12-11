# Round 19: Read a bounded byte range

Add `read_range(path, start, length=None)` seeking to a nonnegative byte offset and returning at most `length` bytes, or everything through EOF when `length` is `None`. A negative or non-integer `start`/`length`, or a boolean, raises `ValueError`; offsets beyond EOF return `b''`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_range('blob.bin', 2, 3) == b'cde'`.
- `root.read_range('blob.bin', 10) == b''`.

Errors and side effects:
Read-only seek; no data before `start` is returned.
