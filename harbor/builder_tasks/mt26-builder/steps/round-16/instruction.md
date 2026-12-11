# Round 16: Iterate raw byte lines

Add lazy `iter_byte_lines(path)` yielding the raw lines of a binary file in order, keeping the `b'\n'` terminator on terminated lines and returning a final unterminated line as is. Empty files yield nothing.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.iter_byte_lines('raw.bin')) == [b'a\n', b'b\x00c']`.
- `list(root.iter_byte_lines('empty.bin')) == []`.

Errors and side effects:
Read-only binary stream; no decoding or newline translation.
