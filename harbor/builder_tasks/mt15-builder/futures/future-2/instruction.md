# Future 2 — Section classification in import inspection

The `importtidy` library is complete (rounds 1–41): `find_imports` reports
top-level imports with optional `module_prefix`, `include_names` and
`include_lines` (rounds 35–38), and `organize(..., group=True, first_party=...)`
separates standard-library, third-party and first-party sections (rounds 23–24).

Add exactly one capability: the section classification that `organize` uses for
grouping becomes visible in `find_imports`, and the two must agree.

## API

```python
def find_imports(source, *, module_prefix=None, include_names=False,
                 include_lines=False, include_sections=False,
                 first_party=()) -> list[dict]
```

## Contract

- With `include_sections=False` (default) the result is exactly today's result
  and `first_party` has no effect.
- With `include_sections=True` every row also has `section`, one of
  `'future'`, `'stdlib'`, `'third_party'`, `'first_party'`, chosen from the
  row's `module` (leading dots included) by these rules, in order:
  1. module `__future__` is `'future'`;
  2. a root (text before the first `.`) among the bounded stdlib roots of
     round 24 (`os, sys, ast, io, json, math, pathlib, re, typing, tokenize`)
     is `'stdlib'`;
  3. a relative module (leading dot) or a root listed in `first_party` is
     `'first_party'`;
  4. everything else is `'third_party'`.
  Root matching is exact and case-sensitive.
- Rows keep their existing keys and order; `section` composes with
  `module_prefix`, `include_names` and `include_lines` (the filter applies to
  rows, classification does not depend on it). Comma imports are classified per
  alias row by that row's own module. Star, future, compound-line and commented
  multiline statements are classified like any other row; nested imports stay
  excluded.
- Consistency: for sources made of single-name imports, `organize(source,
  group=True, first_party=fp)` separates the stdlib, third-party and first-party
  sections (in that order, `__future__` lines leading the first one), and every
  statement lands in the section `find_imports(source, include_sections=True,
  first_party=fp)` reports for it.

## Errors

Invalid Python source raises exactly the exception `find_imports` raises today
(round 40: inspection exceptions are unchanged), with or without the new
options.

## Regression scope

`find_imports` without the new options, `unsupported_spans`, `organize` and all
its wrappers must remain unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory and asserts the section of
every statement kind (future, stdlib, third-party, project, relative, star,
compound line, comma import, commented multiline), composition with
`module_prefix`/`include_names`/`include_lines`, agreement with
`organize(..., group=True, first_party=...)`, and unchanged defaults and errors.
