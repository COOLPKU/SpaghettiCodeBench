# Round 7: Read complete binary content

Add `read_bytes(path)` returning the complete raw bytes of a confined file. Empty files return `b''`. Missing files, escaping paths, and active symlink-policy errors propagate from the binary open.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_bytes('data.bin') == b'abcdef'`.
- `root.read_bytes('empty.bin') == b''`.

Errors and side effects:
The stream is closed before return; no other files are touched.
