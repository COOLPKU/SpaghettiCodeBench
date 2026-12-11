# Refuse files above a configured size

Callers that point a `datashelf` reader at untrusted directories want a hard
ceiling on the size of any file the reader will open, regardless of which read
API they use. Today only `read_chunks(..., max_bytes=)` has a limit, and it
applies to one call.

## Requirement

Give `DataRoot` a size cap configured through the existing `config` mapping
under the key `max_file_size`, and add the public class
`FileTooLargeError(ValueError)` to the `datashelf` namespace.

- `max_file_size` is `None`, absent, or a non-negative `int` (not a `bool`).
  Any other value makes the `DataRoot(...)` constructor raise `ValueError`.
  The `config` snapshot still reports the mapping exactly as supplied.
- When the cap is set, every operation that opens a file's content refuses a
  file whose size in bytes is **greater than** the cap, by raising
  `FileTooLargeError`. A file whose size equals the cap is read normally; with
  a cap of `0` only empty files can be read.
- The error has public attributes `path` (the argument as supplied, as text
  via `os.fspath`), `size` (the file size in bytes) and `limit` (the cap).
- The cap is checked against the file size, not against the number of bytes a
  call would read: `read_range` and `read_prefix` of a single byte from an
  oversized file are refused too, and so is the first step of a lazy iterator
  such as `iter_lines` (the error appears when iteration begins).
- Order of failures is unchanged: `RootEscapeError` and `SymlinkPolicyError`
  from `resolve`, then `FileNotFoundError` for a missing file, and only then
  `FileTooLargeError`. A symlink allowed by `symlinks="inside"` is measured by
  the size of the file it points to.
- Batch operations (`read_many*`, `file_summaries`, `build_manifest`) stop at
  the first oversized entry. `verify_manifest` does not report an oversized
  file as a mismatch; the `FileTooLargeError` propagates.
- Operations that never open content, namely `resolve`, `metadata` and
  `file_uri`, ignore the cap.

## Observable contract

- With `config={"max_file_size": 64}`, a 64-byte file is readable by
  `read_bytes`, `read_text`, `digest`, `read_json`, and every other content
  API, while a 65-byte file raises `FileTooLargeError` from each of them.
- Without the key, or with `max_file_size=None`, nothing is refused.
- The configured `encoding` default still applies to files under the cap.

## Regression scope

Unchanged: results of every read API on files within the cap, error types and
ordering listed above, `metadata` field values, symlink policy, root
confinement, and configuration copy semantics.
