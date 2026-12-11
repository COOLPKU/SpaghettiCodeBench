# Future 5 — Case-insensitive import ordering

The `importtidy` library is complete (rounds 1–41): `organize` orders plain
modules, comma-import aliases, from-import modules and from-import names
lexically (rounds 1, 6, 7, 17), keeps plain imports before from-imports, honors
`first_party`/`group` sections, `unique`, `line_length`/`indent`, and every
wrapper forwards `**options` to it.

Add exactly one capability: an opt-in `ignore_case` ordering policy.

## API

```python
def organize(source, *, ..., ignore_case=False) -> str   # every existing keyword unchanged
```

## Contract

- `ignore_case=False` (default) keeps today's ordering exactly.
- With `ignore_case=True` every place where `organize` orders names compares
  `str.casefold()` of the text first and the original text second (so ties
  between spellings differing only by case are broken by ordinary code-point
  order, e.g. `A` before `a`): plain-import modules, the aliases of a comma
  import (by original name, then alias), from-import module names (leading dots
  included), and from-import names (by original name, then alias). The tests
  use ASCII names only.
- Everything else is unchanged: plain imports still precede from-imports,
  `__future__` imports stay first and unchanged, boundaries and gaps still split
  blocks, trailing comments travel with their statement, wrapping/indent,
  `unique` (identical rendered statements only, case-sensitively), CRLF and
  missing-final-newline handling.
- Section classification stays exact and case-sensitive: `first_party` roots and
  the stdlib roots of round 24 match only their exact spelling (`OS` is not
  `os`); sections are ordered as before, and `ignore_case` orders names inside
  each section.
- The output is compilable, and organizing it again with the same options
  returns it unchanged.
- It is a normal option: `needs_organizing`, `diff`, `organize_result`,
  `organize_stream`, `write_organized`, `read_organized` and `organize_file`
  accept and forward it.
- `ignore_case` must be a `bool`; any other value raises `ValueError`.

## Errors

Invalid Python source raises `SourceError` as before, with or without the
option; `ValueError` for an invalid `line_length` is unchanged. A failing
call writes nothing and modifies no file or stream beyond what the wrapper
already promised.

## Regression scope

Without `ignore_case=True` every earlier behavior of `organize`, its wrappers,
`unsupported_spans` and `find_imports` must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory and is table-driven over
`organize` (modules, comma aliases, from modules and names, relative modules,
exact-case sections, barriers, `unique`, wrapping, comments, future imports,
CRLF, missing final newline, idempotence) and over `needs_organizing`, `diff`,
`organize_result`, `organize_stream`, `write_organized`, `read_organized` and
`organize_file`, plus validation and regression checks.
