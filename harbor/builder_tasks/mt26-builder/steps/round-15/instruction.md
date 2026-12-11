# Round 15: Count physical lines from raw bytes

Add `line_count(path)` counting newline bytes plus one for a final unterminated nonempty line. Empty content returns zero. The count uses raw bytes, so decoding is not attempted and arbitrary binary content is accepted.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `b'a\nb\nc'` counts as 3, `b'a\n'` as 1, `b''` as 0, and `b'last'` as 1.
- No text decoding error is raised for binary bytes.

Errors and side effects:
Read-only chunked scan; no line content is returned or stored.
