# Round 13: Iterate text lines with raw terminators

Add lazy `iter_lines(path)` that yields text lines in file order with their original line terminators, including `\r\n`, and without adding a terminator to a final unterminated line. The returned object is its own iterator; the stream stays open only while iterating.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `a\nb\r\nc`, `list(root.iter_lines('lines.txt')) == ['a\n', 'b\r\n', 'c']`.
- `iter(root.iter_lines('lines.txt')) is root.iter_lines('lines.txt')` is false for two calls but each result is an iterator.

Errors and side effects:
Read-only lazy stream; closing or exhausting the generator releases the file.
