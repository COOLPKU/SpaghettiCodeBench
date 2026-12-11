# Future 5 — `pointer_apply`: ordered operations over the pointer helpers

The canonical app resolves JSON Pointers (`resolve_pointer`, rounds 33-35) and edits a
document immutably with `pointer_set` (round 36, existing target replaced),
`pointer_add` (round 37, add/insert, `-` appends) and `pointer_remove` (round 38).
This future adds one function that runs several such edits in order, so every
published pointer rule (escapes, canonical indices, error classes, copy-on-path
identity) must hold at each step.

## Required behavior

```python
fieldwire.pointer_apply(document, operations) -> new document
```

`operations` is an iterable of operation mappings, consumed once and applied in
order; each operation sees the document produced by the previous one. An operation is
a mapping with:

| `op` | keys | behavior |
|---|---|---|
| `"add"` | `path`, `value` | exactly `pointer_add(current, path, value)` |
| `"replace"` | `path`, `value` | exactly `pointer_set(current, path, value)` |
| `"remove"` | `path` | exactly `pointer_remove(current, path)` |
| `"test"` | `path`, `value` | `resolve_pointer(current, path)` must be `==` to `value`; the document is unchanged (an empty `path` tests the whole document) |

- The result is the document after the last operation. Containers along each edited
  path are copied; every untouched branch keeps identity with the input document,
  and `value` objects are stored as given (identity kept).
- The input document, the operation mappings and their `value` objects are never
  mutated, whether the call succeeds or fails. An empty `operations` iterable returns
  a document equal to the input.
- Paths use the published pointer syntax: `~0`/`~1` escapes, canonical array indices,
  `-` (append) for `add`, and a nonempty pointer for `add`/`replace`/`remove`.

## Errors

The call is all-or-nothing: if any operation fails, the exception propagates and no
partial result is returned.

- An operation that is not a mapping, a path that is not a string, or an `operations`
  argument that is a `str`, `bytes`, mapping or other non-iterable raises `TypeError`.
- A missing or unsupported `op` name (anything other than the four above, for example
  `"move"`), a missing `path`, or a missing `value` for `add`/`replace`/`test` raises
  `ValueError`. These shape checks happen for an operation before its pointer is used.
- A failed `test` raises `ValueError`.
- Pointer failures keep their published classes: `KeyError` for a missing member
  (`replace`, `remove`, `test`),
  `IndexError` for an out-of-range index, `ValueError` for malformed pointers, bad `~`
  escapes, non-canonical indices and the empty pointer on `add`/`replace`/`remove`,
  and `TypeError` for traversal into a scalar.

## Regression scope

Unchanged canonical behavior: `resolve_pointer`, `pointer_set`, `pointer_add`,
`pointer_remove`, `pointer_exists`, `pointer_paths`, `validate_local_refs`, and all
model helpers.
