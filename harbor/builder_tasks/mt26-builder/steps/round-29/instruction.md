# Round 29: Batch CSV records

Add lazy `csv_batches(path, batch_size, *, delimiter=',', encoding=None)` yielding lists of header-keyed dictionaries; only the final batch may be shorter. A non-positive, boolean, or non-integer size raises `ValueError` when iteration begins. Empty input yields nothing.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.csv_batches('records.csv', 1))` yields two one-row batches.
- `list(root.csv_batches('records.csv', 0))` raises `ValueError`.

Errors and side effects:
Read-only; each record appears in exactly one batch in source order.
