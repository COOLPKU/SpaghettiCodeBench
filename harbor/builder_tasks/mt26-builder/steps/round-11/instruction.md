# Round 11: Digest raw file bytes

Add `digest(path, algorithm='sha256')` returning lowercase hexadecimal output for the complete raw file. Use `hashlib.new` and update it incrementally; unsupported algorithm names propagate `ValueError` from `hashlib`. Empty files hash their empty byte string.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.digest('data.bin') == hashlib.sha256(b'abcdef').hexdigest()`.
- `root.digest('data.bin', 'md5') == hashlib.md5(b'abcdef').hexdigest()`.

Errors and side effects:
Read-only; the selected algorithm is not persisted.
