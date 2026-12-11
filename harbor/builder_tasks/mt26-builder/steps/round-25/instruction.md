# Round 25: Collect a complete CSV table

Add `read_csv(path, *, delimiter=',', encoding=None, **reader_options)` returning `list(iter_csv(...))`. Empty input returns `[]`; parsing behavior is unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_csv('records.csv')` contains the header and two data rows.
- `root.read_csv('empty.csv') == []`.

Errors and side effects:
Read-only; all rows are materialized in order.
