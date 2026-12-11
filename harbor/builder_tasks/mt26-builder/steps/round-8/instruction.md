# Round 8: Open text with a configured encoding

Add `open_text(path, *, encoding=None, newline=None)` returning a text stream. When `encoding` is omitted, use the root config's `encoding` value, falling back to `'utf-8'`; an explicit encoding wins. `newline` is forwarded to Python's text open unchanged. Root confinement and symlink policy apply.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Config `{'encoding': 'latin-1'}` decodes `b'caf\xe9'` as `'café'`.
- `newline=''` preserves `'a\r\nb\r\n'`, while `newline=None` normalizes it to `'a\nb\n'`.

Errors and side effects:
Returns a new text stream; decoding failures propagate as `UnicodeDecodeError`.
