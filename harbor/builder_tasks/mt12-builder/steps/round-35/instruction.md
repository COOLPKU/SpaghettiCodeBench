# Round 35: Decode pointer escape sequences

Decode `~1` to `/` and `~0` to `~` in each pointer segment before lookup. Any other `~` sequence, including a trailing `~`, raises ValueError. Escapes apply to object keys and array-indices alike before validation.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `resolve_pointer({'a/b': {'c~d': 1}}, '/a~1b/c~0d') == 1`.
- `'/a~2b'` and `'/a~'` raise ValueError.

Errors and side effects:
Malformed escapes raise ValueError before any lookup; valid escapes produce the exact key text.
