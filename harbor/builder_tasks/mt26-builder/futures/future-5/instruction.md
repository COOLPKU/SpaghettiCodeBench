# Reject ragged CSV records in header-keyed reads

The header-keyed CSV helpers pair each record with the first row and quietly
tolerate records of a different width: a short row loses its trailing columns
and a long row loses its extra fields. Callers that load machine-generated
exports want a hard failure instead, in every helper that uses the header.

## Requirement

Add a keyword-only option `strict=False` to `DataRoot.select_csv_columns`,
`filter_csv_rows`, `csv_batches` and `count_csv_rows`, and add the public class
`CSVShapeError(ValueError)` to the `datashelf` namespace with the public
attributes `record_number`, `expected` and `actual`.

- `strict=False` is the default and is exactly the published behavior.
- With `strict=True`, the first data record whose number of parsed fields is
  not equal to the number of header fields raises `CSVShapeError`.
  `expected` is the header width, `actual` is the width of the offending
  record, and `record_number` is its one-based position among all CSV
  records, where the header is record 1 and the first data record is 2. A
  quoted field that spans several physical lines is still one record.
- The check covers the complete record, not just the columns a caller asked
  for: `select_csv_columns(..., ["id"], strict=True)` also rejects a record that
  has extra fields after the columns it selects.
- `delimiter` and `encoding` combine with `strict` as they do today.
- `select_csv_columns` and `count_csv_rows` raise before returning; they never
  return a partial result. `filter_csv_rows` and `csv_batches` stay lazy: the
  error appears when the failing record is reached, records before it have
  already been yielded (for filters: the matching ones), and a batch is
  yielded only once it is full or the input has ended, so a partly filled
  batch that precedes the failing record is never yielded.
- The published failures keep their precedence: `select_csv_columns` still
  raises `KeyError(name)` for an unknown requested column before any record is
  checked, `csv_batches` still raises `ValueError` for an invalid `batch_size`
  when iteration begins, and an empty file or a header-only file yields
  `[]`/nothing/`0` under `strict=True`.

## Observable contract

- For `id,name` / `1,Ada` / `2` / `3,Lin`, `count_csv_rows` returns `3` by
  default and raises `CSVShapeError` with `record_number == 3`, `expected == 2`,
  `actual == 1` under `strict=True`.
- For `id,name` / `1,"a\nb"` / `2,x,y`, the third record is the long one:
  `record_number == 3`, `expected == 2`, `actual == 3`.
- A file whose records all have the header width returns the same results with
  and without `strict`.

## Regression scope

Unchanged: results under the default, `iter_csv`, `read_csv`, `csv_header`,
`iter_tsv`, the `KeyError` and `ValueError` contracts above, path confinement,
symlink policy, and the encoding policy.
