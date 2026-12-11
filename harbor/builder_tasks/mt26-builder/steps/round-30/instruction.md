# Round 30: Count CSV data rows

Add `count_csv_rows(path, *, delimiter=',', encoding=None)` counting parsed data rows while excluding exactly one header row. Empty input and a header-only file both return zero; parsing errors propagate.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.count_csv_rows('records.csv') == 2`.
- `root.count_csv_rows('header.csv') == 0`.

Errors and side effects:
Read-only; rows are counted without being returned.
