# Future 4 — Merge repeated from-imports of one module

The `importtidy` library is complete (rounds 1–41): `organize` sorts each
contiguous supported import block, treats star imports, semicolon-compound
lines, commented multiline imports, blank/comment gaps and executable statements
as boundaries, renders from-imports on one line or wrapped per `line_length` /
`indent`, supports `unique`, `group` and `first_party`, and every wrapper forwards
`**options` to it.

Add exactly one capability: an opt-in `merge_from` policy that combines several
`from` statements of the same module into one.

## API

```python
def organize(source, *, ..., merge_from=False) -> str   # every existing keyword unchanged
```

## Contract

- `merge_from=False` (default) keeps today's behavior exactly.
- With `merge_from=True`, inside each contiguous supported import block, all
  from-import statements with the same module text (leading dots included,
  compared exactly) are replaced by one statement. Its names are the union of
  the statements' `(name, alias)` pairs ordered by original name and then alias
  (round 17), each distinct pair appearing once. The merged statement is
  rendered, wrapped, sectioned (`group`/`first_party`) and ordered exactly like
  any other from-import, and `unique` continues to apply.
- A statement alone for its module is not merged and is rendered as before.
- Never merged: `__future__` statements, plain `import` statements, from-imports
  carrying a trailing comment (they stay as separate statements), and anything
  that is a boundary: star imports, semicolon lines, commented multiline imports,
  blank-line or comment gaps, executable statements. Nothing is merged across a
  boundary; every block is merged independently.
- Parenthesized and backslash-continued comment-free statements take part like
  one-line ones. Trailing-newline and CRLF handling are unchanged.
- The output is compilable, and organizing it again with the same options
  returns it unchanged.
- It is a normal option: `needs_organizing`, `diff`, `organize_result`,
  `organize_stream`, `write_organized`, `read_organized` and `organize_file`
  accept and forward it (for instance `needs_organizing` is `True` for
  `'from pkg import a\nfrom pkg import b\n'` with `merge_from=True`).
- `merge_from` must be a `bool`; any other value raises `ValueError`.

## Errors

Invalid Python source raises `SourceError` as before, with or without the
option; `ValueError` for an invalid `line_length` is unchanged. A failing
call writes nothing and modifies no file or stream beyond what the wrapper
already promised.

## Regression scope

Without `merge_from=True` every earlier behavior of `organize`, its wrappers,
`unsupported_spans` and `find_imports` must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory and is table-driven over
`organize` (alias/relative/parenthesized/continued statements, barriers, gaps,
future imports, wrapping, sections, `unique`, CRLF, missing final newline,
idempotence) and over `needs_organizing`, `diff`, `organize_result`,
`organize_stream`, `write_organized`, `read_organized` and `organize_file`,
plus validation and regression checks.
