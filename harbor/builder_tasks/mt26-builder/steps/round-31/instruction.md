# Round 31: Parse TSV rows lazily

Add lazy `iter_tsv(path, *, encoding=None, **reader_options)` with tab-delimiter CSV semantics. Empty fields are preserved, and reader options are forwarded.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(root.iter_tsv('table.tsv')) == [['a', 'b'], ['1', '2']]`.
- A trailing empty field is returned as `''`, not dropped.

Errors and side effects:
Read-only lazy parsing; delimiter is fixed to a tab.
