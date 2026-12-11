# Reject duplicate keys in JSON and JSON Lines input

Python's JSON decoder silently keeps the last value when an object repeats a
key, so `{"id": 1, "id": 2}` loads as `{"id": 2}`. Callers that ingest
untrusted exports want that to be an error, with the same diagnostics the
reader already gives for other malformed JSON.

## Requirement

Add a keyword-only option `duplicate_keys="last"` to `DataRoot.read_json`,
`iter_jsonl`, `iter_jsonl_nonblank`, `read_jsonl` and `jsonl_batches`, and add
the public class `DuplicateKeyError(ValueError)` to the `datashelf` namespace
with a public attribute `key` holding the repeated key.

- `"last"` is the default and is the published behavior: the last value wins.
- `"error"` makes any JSON object, at any nesting depth (inside lists and
  inside other objects), that contains the same key twice an error. Keys are
  compared after decoding, so `{"a": 1, "\u0061": 2}` repeats `a`. The same key
  in two different objects, or at different depths, is not a duplicate.
- `read_json(..., duplicate_keys="error")` raises `DuplicateKeyError`.
- The JSON Lines readers keep their published diagnostic: a duplicate in a
  record raises `JSONLDecodeError` whose `line_number` is the one-based
  **physical** line (blank lines skipped by `iter_jsonl_nonblank` still
  count), whose `cause` is the `DuplicateKeyError`, and whose `__cause__` is
  that same exception. Earlier valid records may already have been yielded.
  `read_jsonl` yields no partial list; `jsonl_batches` yields only complete
  batches before the failing record.
- Any value other than the two strings `"last"` and `"error"` raises
  `ValueError`: from `read_json` and `read_jsonl` when called, and from the
  lazy methods when iteration begins, before the file is opened (so it wins
  over a missing file). This check does not depend on the file content.
- `duplicate_keys` combines with the existing `encoding` option and the
  configured encoding default.

## Observable contract

- A file `{"a": 1, "a": 2}` reads as `{"a": 2}` by default and with
  `duplicate_keys="last"`, and raises `DuplicateKeyError` (`key == "a"`) with
  `"error"`.
- `{"a": 1, "b": {"a": 2}}` and `[{"a": 1}, {"a": 2}]` are accepted by
  `"error"`; `{"x": [{"k": 1, "k": 2}]}` is rejected.
- A JSONL file whose third physical line repeats a key, with a blank second
  line, reports `line_number == 3` through `iter_jsonl_nonblank`.

## Regression scope

Unchanged: results and errors under the default, `json.JSONDecodeError` from
`read_json`, `JSONLDecodeError` for malformed lines (blank lines are still
invalid for `iter_jsonl`), `batch_size` validation of `jsonl_batches`,
encoding policy, path confinement, symlink policy.
