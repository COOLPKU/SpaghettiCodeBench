# Round 27: Project selected CSV columns

Add `select_csv_columns(path, columns, *, delimiter=',', encoding=None)` using the first row as headers. Return one dictionary per data row, keyed in the requested column order. Empty input returns `[]`; the first requested header not present raises `KeyError(name)`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.select_csv_columns('records.csv', ['name']) == [{'name': 'Ada'}, {'name': 'Lin'}]`.
- An unknown column raises `KeyError` whose first argument is that name.

Errors and side effects:
Only the requested columns are materialized; row order is preserved.
