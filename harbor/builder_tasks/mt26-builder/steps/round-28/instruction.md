# Round 28: Filter CSV rows with a predicate

Add lazy `filter_csv_rows(path, predicate, *, delimiter=',', encoding=None)` yielding header-keyed dictionaries for data rows whose `predicate(row)` is truthy. The header is not yielded, source order is preserved, and empty input yields nothing.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Selecting `row['id'] == '2'` yields only `{'id': '2', 'name': 'Lin'}`.
- A false predicate yields an empty iterator.

Errors and side effects:
Read-only lazy iteration; predicate exceptions propagate.
