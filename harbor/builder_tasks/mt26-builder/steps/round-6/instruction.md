# Round 6: Open a confined file in binary mode

Add `open_bytes(path)` returning a binary file object for an existing target. The target goes through `resolve`, so root confinement and the active symlink policy apply. A missing file raises `FileNotFoundError`; the caller owns the returned stream.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `with root.open_bytes('data.bin') as stream: stream.read() == b'\x00abc'`.
- An escaping target raises `RootEscapeError` before opening.

Errors and side effects:
Returns a new binary stream; no file content is copied or modified.
