# Address a fragment inside a file URI

The canonical `datashelf` reader renders one existing file as a `file://` URI.
Callers need to point at a location inside that document, such as a CSV record
or a line range, without changing the file the URI identifies.

## Requirement

Extend `DataRoot.file_uri(path, *, fragment=None)` with an optional fragment.

- `fragment=None` returns exactly the canonical URI, byte for byte.
- A non-empty string fragment is percent-encoded and appended after a single
  `#`. Encoding is `urllib.parse.quote(fragment, safe="!$&'()*+,;=:@/?-._~")`;
  characters outside that safe set, including space, `#`, `%`, and non-ASCII
  characters, are UTF-8 percent-encoded.
- The path portion is produced by the canonical logic and is never altered by
  the fragment.
- A non-string fragment raises `TypeError`; an empty string raises
  `ValueError`. Both checks happen only after the target is resolved and
  confirmed to be a file, so target errors still win.
- A missing target or a directory target raises `FileNotFoundError`; escaping
  targets raise `RootEscapeError`; denied symlinks raise `SymlinkPolicyError`
  regardless of the requested fragment.

## Observable contract

- `file_uri("data.csv", fragment="row=2")` is the canonical URI plus
  `"#row=2"`.
- `file_uri("data.csv", fragment="row 2/é")` ends with
  `"#row%202/%C3%A9"`.
- `file_uri("data.csv", fragment="a b#c%d")` ends with
  `"#a%20b%23c%25d"`.
- `file_uri("data.csv")` and `file_uri("data.csv", fragment=None)` both equal
  the canonical URI.

## Regression scope

Unchanged: default URI encoding, missing-file handling, symlink policy, and
all read APIs (`read_text`, `read_bytes`, `read_json`, `metadata`).
