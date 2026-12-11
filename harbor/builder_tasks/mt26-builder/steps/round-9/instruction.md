# Round 9: Read complete text content

Add `read_text(path, *, encoding=None)` returning the complete decoded text using the same encoding policy as `open_text`. The stream is closed before return. Invalid bytes propagate the standard `UnicodeDecodeError`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Latin-1 config reads `b'caf\xe9'` as `'café'`.
- ASCII decoding of UTF-8 `'naïve'` raises `UnicodeDecodeError`.

Errors and side effects:
Read-only; no newline rewriting beyond the text stream's default universal newline mode.
