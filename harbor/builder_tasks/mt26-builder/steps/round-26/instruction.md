# Round 26: Read only the CSV header

Add `csv_header(path, *, delimiter=',', encoding=None)` returning the first parsed row as a list without consuming the rest of the file. Empty input returns `[]`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.csv_header('records.csv') == ['id', 'name']`.
- `root.csv_header('empty.csv') == []`.

Errors and side effects:
Read-only; only the first row is requested from the CSV iterator.
