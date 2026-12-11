# Future 3 — All-or-nothing batch organizing of explicit files

The `importtidy` library is complete (rounds 1–41): `organize_file(path,
**options)` rewrites one local UTF-8 file, `read_organized(path, *,
encoding='utf-8', **options)` returns the organized text of one file, and every
`organize` option (`unique`, `group`, `first_party`, `line_length`, `indent`) is
forwarded by the wrappers.

Add exactly one capability: a batch rewrite of an explicit list of files that
validates everything before it writes anything.

## API

```python
def organize_files(paths, *, encoding='utf-8', dry_run=False, **options) -> list[bool]
```

## Contract

- `paths` is any iterable of `str` or `Path` file paths, consumed once, in
  order; there is no discovery or globbing. An empty iterable returns `[]`.
- Each file is read with exactly the requested codec (no codec inference from
  coding cookies, no fallback), keeping newline bytes as they are, and organized
  with `organize(source, **options)`.
- The result is a list with one `bool` per path in input order: whether that
  file's organized text differs from its current text.
- Phase order: every file is read and organized first; only when all of them
  succeeded are the changed files written, encoded with the same codec and with
  their newline bytes preserved. Unchanged files are never rewritten (bytes,
  inode and mtime stay as they were). No temporary or extra files are left.
- `dry_run=True` performs the whole first phase (so errors are still raised),
  returns the same list, and writes nothing.
- The result for each path equals what `organize_file`/`read_organized` would
  produce for it on its own.

## Errors

If any file fails, no file is written. The error of the first failing path in
input order propagates unchanged: `SourceError` for invalid Python source,
`UnicodeDecodeError` when the bytes do not decode with `encoding`,
`FileNotFoundError` and other `OSError`s from reading, `LookupError` for an
unknown codec. The same holds with `dry_run=True`.

## Regression scope

`organize_file` (UTF-8, in place, one file), `read_organized`, `organize`,
`organize_result`, the stream, diff and inspection APIs must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory and asserts per-file
results and byte-exact rewriting (LF and CRLF), option forwarding, dry-run,
all-or-nothing behavior with a syntax error, a decode error or a missing file in
different positions, explicit codecs (`latin-1`, `cp1252`, `utf-16`, `utf-8`)
including a misleading coding cookie, and regression checks of `organize_file`
and `read_organized`.
