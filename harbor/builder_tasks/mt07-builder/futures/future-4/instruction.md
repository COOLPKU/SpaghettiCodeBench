# Future 4 — null marker for ordinary CSV

The canonical app ships the `fluxslice` package. `TableList.to_csv` writes
ordinary CSV in which `None` and missing values become empty cells, and
`TableList.from_csv` reads a headered CSV into one string-typed table whose
cells are always strings. An empty cell therefore cannot be told apart from an
empty string, and a null cannot survive a round trip under another spelling.
This change adds exactly one capability: a configurable null marker used by both
directions.

## Required behavior

Extend the signatures to
`TableList.to_csv(columns=None, delimiter=',', null='')` and
`TableList.from_csv(text, delimiter=',', null=None)`.

- `to_csv(..., null=marker)`: every cell whose value is `None`, or whose label is
  missing from the record (including explicit `columns` that a table does not
  declare), is written as the text `marker`, quoted by the CSV writer like any
  other cell. Header cells, delimiter handling, line endings, header inference,
  the empty-result rule (`''` when no header can be inferred) and every
  non-null cell are exactly as in canonical41. `null=''` (the default) is
  canonical41 behavior.
- A non-null value whose text equals a **non-empty** marker is ambiguous and is
  rejected (see Errors); a non-empty marker never changes how empty-string values
  are written.
- `from_csv(text, ..., null=marker)`: when `marker` is a `str`, every **data**
  cell exactly equal to `marker` becomes `None` in the table's records; all other
  cells stay the strings they were, including `''` when the marker is non-empty.
  The header row is never converted. With `marker == ''` empty cells become
  `None`. `null=None` (the default) is canonical41 behavior: cells stay strings.
- For equal delimiter and marker, `from_csv(to_csv(tables, delimiter=d, null=m),
  delimiter=d, null=m)` yields records whose `None` cells are exactly the cells
  that were `None` or missing in the source and whose other cells are the CSV
  text that was written.
- `to_csv` and `from_csv` do not modify their inputs; a rejected call returns
  nothing.

## Errors

`ValueError` when:

- `to_csv`'s `null` is not a `str` (including `None`), or `from_csv`'s `null` is
  neither `None` nor a `str`, even when the table list or text is empty;
- `to_csv` meets a non-null value whose text equals a non-empty `null`;
- the published `to_csv` / `from_csv` errors of canonical41 still apply (for
  example duplicate or mismatched-width headers and rows in `from_csv`).

## Regression scope

Ordinary CSV export with quoting, custom delimiters, explicit and inferred
headers, datetimes and empty tables; CSV import with quoted delimiters/newlines,
skipped blank rows, header-only and empty input; `TableList.to_points`,
`FluxTable.from_records`, table transforms and every `WriteApi` /
`HttpTransport` behavior remain exactly as in canonical41 and must keep passing.
