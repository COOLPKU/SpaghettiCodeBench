# Round 24: Parse CSV rows lazily

Add lazy `iter_csv(path, *, delimiter=',', encoding=None, **reader_options)` yielding `csv.reader` rows with `newline=''`. Standard CSV quoting and the supplied delimiter and reader options apply. The header is yielded as an ordinary row.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.iter_csv('records.csv')) == [['id', 'name'], ['1', 'Ada'], ['2', 'Lin']]`.
- `list(root.iter_csv('semi.csv', delimiter=';'))` parses semicolon fields.

Errors and side effects:
Read-only lazy text stream; CSV parsing errors propagate unchanged.
