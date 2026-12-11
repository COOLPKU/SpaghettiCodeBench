# Round 37: Batch JSON Lines records

Add lazy `jsonl_batches(path, batch_size, *, encoding=None)` yielding lists of decoded records with only the final batch shorter. A non-positive, boolean, or non-integer size raises `ValueError` when iteration begins. Empty input yields nothing.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.jsonl_batches('records.jsonl', 2)) == [[{}, []], [1]]`.
- A batch size of `-1` raises `ValueError`.

Errors and side effects:
Read-only; each record appears once in source order.
