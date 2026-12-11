# Round 34: Decode JSON Lines records lazily

Add lazy `iter_jsonl(path, *, encoding=None)` decoding each physical line independently. Blank lines are invalid. Malformed JSON raises `JSONLDecodeError` with the one-based physical `line_number`, the original `JSONDecodeError` as `.cause`, and exception chaining.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Two valid records decode in order, including a list value.
- A malformed second line raises with `line_number == 2` and `__cause__ is cause`.

Errors and side effects:
Read-only lazy decode; earlier valid records may have been yielded before the error.
