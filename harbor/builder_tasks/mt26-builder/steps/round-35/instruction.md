# Round 35: Skip blank JSON Lines records

Add lazy `iter_jsonl_nonblank(path, *, encoding=None)` ignoring whitespace-only physical lines while decoding every other line. Diagnostics still report the original one-based physical line numbers.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Whitespace-only lines between two records are skipped and both records are yielded.
- A malformed nonblank line reports its physical line number.

Errors and side effects:
Read-only lazy decode; only whitespace-only lines are skipped.
