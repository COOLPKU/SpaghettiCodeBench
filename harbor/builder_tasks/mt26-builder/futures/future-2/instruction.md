# Tolerate missing files in ordered batch reads

Callers that probe a list of expected files (a nightly drop folder, a partially
synced mirror) currently get a `FileNotFoundError` from the first absent entry
and lose every result before it. They want the existing ordered batches to be
able to leave missing entries out instead.

## Requirement

Add a keyword-only `missing="error"` option to these `DataRoot` batch methods:
`read_many`, `read_many_bytes`, `read_many_text`, `file_summaries` and
`build_manifest`.

- `missing="error"` is the default and is exactly the published behavior: the
  first missing target raises `FileNotFoundError`.
- `missing="skip"` omits every entry whose target does not exist and returns
  the remaining results in input order, duplicates included. Entries are
  evaluated independently, so a path listed twice is skipped twice if it is
  missing. If nothing exists the result is `[]`.
- Only a missing target (`FileNotFoundError` from the underlying read) is
  skipped. Every other failure still stops the batch and propagates unchanged:
  `RootEscapeError`, `SymlinkPolicyError`, and `UnicodeDecodeError` from
  `read_many_text`.
- Any value other than the two strings `"error"` and `"skip"` (for example
  `None`, `"SKIP"`, `True`) raises `ValueError`, before any path is read and
  even when the path list is empty.
- Skipped entries leave no placeholder; each returned item has exactly the
  shape it has today (`(path, bytes)`, `(path, str)`, summary mapping,
  manifest mapping, where `path` is the original argument).
- `read_many_text` keeps its `encoding` option and the configured encoding
  default; `build_manifest` still contains only `path`, `size`, `sha256`.

## Observable contract

- With `a.txt` and `b.txt` present, `read_many(["a.txt", "gone.txt", "b.txt",
  "a.txt"], missing="skip")` returns the pairs for `a.txt`, `b.txt`, `a.txt`.
- `file_summaries(["gone.txt"], missing="skip") == []`.
- `read_many(["a.txt", "gone.txt"])` still raises `FileNotFoundError`.
- `read_many(["../x"], missing="skip")` still raises `RootEscapeError`.

## Regression scope

Unchanged: result shapes and order of all five methods under the default,
`verify_manifest` (a missing file is still a mismatch), `read_bytes`,
`read_text`, `file_summary`, path confinement, symlink policy, and
configuration copy semantics.
