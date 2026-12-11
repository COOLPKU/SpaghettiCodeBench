# Round 22: Read many files explicitly as bytes

Add `read_many_bytes(paths)` with the same ordered raw-byte pair contract as `read_many`. Drags no text decoding, and an empty path list returns `[]`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_many_bytes(['b.txt', 'a.txt']) == [('b.txt', b'B'), ('a.txt', b'A')]`.
- `root.read_many_bytes([]) == []`.

Errors and side effects:
Read-only ordered batch; duplicates are preserved.
