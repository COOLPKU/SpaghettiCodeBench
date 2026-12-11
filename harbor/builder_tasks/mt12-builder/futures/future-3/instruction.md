# Future 3 — `encoded=True` for dotted field paths

The canonical app addresses nested model fields by dotted **Python** names:
`field_paths(cls)` lists leaf paths (round 19), `get_path(instance, path)` reads one
(round 20) and `replace_path(instance, path, value)` rebuilds copies (round 21). Field
metadata (round 6) and `wire(rename=...)` (rounds 7-8) give every field an encoded
name, but these three operations cannot be driven with it. This future adds one
keyword that makes all three speak encoded names.

## Required behavior

```python
fieldwire.field_paths(cls, *, encoded=False)
fieldwire.get_path(instance, path, *, encoded=False)
fieldwire.replace_path(instance, path, value, *, encoded=False)
```

- `encoded=False` (the default) keeps every published behavior.
- With `encoded=True`, **every** dotted segment is an encoded name of the model at that
  level (a `metadata` alias, else the `wire` rename style, else the Python name). Each
  nested model contributes its own aliases.
- `field_paths(..., encoded=True)` returns the same leaves, in the same order and
  with the same recursion rules as the default call (recursion only through fields
  annotated directly with a dataclass class; containers, unions, strings and cyclic
  annotations are leaves), but with encoded segments.
- `get_path(..., encoded=True)` returns the original field value object (identity
  kept) addressed by encoded segments.
- `replace_path(..., encoded=True)` rebuilds copies from the leaf outward with
  `dataclasses.replace` (frozen models included) exactly as in round 21, addressing
  fields by encoded segments; the original and untouched branches keep identity.
- In encoded mode a Python name that differs from the field's encoded name is **not** a
  valid segment (it behaves as an unknown name), mirroring round 9; in default mode an
  encoded name that differs from the Python name is likewise unknown.
- `field_paths(cls, encoded=True)` is the encoded image of `field_paths(cls)`: the
  two tuples have equal length and the i-th path of each addresses the same field,
  and every encoded leaf path is accepted by `get_path(instance, path, encoded=True)`
  on a fully populated instance.

## Errors

Exactly as published for `get_path`/`replace_path`, in both modes: `KeyError` for an
unknown segment, `TypeError` when an intermediate value (or the instance itself) is
not a dataclass instance or the path is not a string, `ValueError` for an empty path
or an empty segment. `field_paths` raises `TypeError` for non-model input (round 19).

## Regression scope

Unchanged canonical behavior: default-mode `field_paths`, `get_path`, `replace_path`,
`replace_fields` (not given the keyword), `fields`, `field_by_encode_name`,
`asdict_encoded_shallow`, schema and pointer helpers.
