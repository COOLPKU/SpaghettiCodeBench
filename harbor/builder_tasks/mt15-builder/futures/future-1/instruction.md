# Future 1 — Strict mode for unsupported import statements

The `importtidy` library is complete (rounds 1–41): `organize` sorts supported
top-level import blocks and preserves star imports, semicolon-compound lines and
commented multiline imports byte-for-byte as barriers (rounds 19–21), and
`unsupported_spans(source)` reports exactly those statements (round 34). The
wrappers `needs_organizing`, `diff`, `organize_result`, `organize_stream`,
`write_organized`, `read_organized` and `organize_file` forward `**options` to
`organize`.

Add exactly one capability: an opt-in `strict` policy that refuses sources
containing statements the organizer can only preserve.

## API

```python
def organize(source, *, ..., strict=False) -> str      # every existing keyword unchanged

class UnsupportedImportError(ValueError):
    spans: tuple[tuple[int, int], ...]
```

`UnsupportedImportError` is importable from `importtidy`. It is a `ValueError`
and is not a `SyntaxError`/`SourceError`.

## Contract

- `strict=False` (the default) keeps today's behavior exactly.
- `strict=True` raises `UnsupportedImportError` when `unsupported_spans(source)`
  is non-empty. The exception's `spans` attribute equals
  `unsupported_spans(source)` (same tuples, same order). When it is empty,
  `strict=True` returns exactly what `strict=False` returns.
- The policy is a normal `organize` option: `needs_organizing`, `diff`,
  `organize_result`, `organize_stream`, `write_organized`, `read_organized`
  and `organize_file` accept `strict=...` and forward it, raising the same
  `UnsupportedImportError` for the same source and leaving their published
  side-effect rules intact (see Errors). It combines with every other option
  (`unique`, `group`, `first_party`, `line_length`, `indent`).
- `strict` must be a `bool`; any other value raises `ValueError`.
- Syntax errors keep precedence: invalid Python raises `SourceError` whether or
  not `strict` is set, never `UnsupportedImportError`.

## Errors

On `UnsupportedImportError` nothing is produced or modified: `organize_file`
leaves the file's bytes, inode and mtime untouched; `write_organized` writes
nothing to the stream and leaves it open; `organize_stream` consumes the stream
like any other failure unless `restore_position=True`, in which case the cursor
is restored; no stream is ever closed. `read_organized` does not modify the
file. File-system errors (`FileNotFoundError`, ...) still propagate as before.

## Regression scope

Without `strict=True` every earlier behavior of `organize` and its wrappers,
`unsupported_spans` and `find_imports` must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory and is table-driven over
`organize`, `needs_organizing`, `diff`, `organize_result`, `organize_stream`,
`write_organized`, `read_organized` and `organize_file`, with star, semicolon and
commented-multiline sources, clean sources, option combinations, invalid source,
stream/file side effects and regression checks of the lenient behavior.
