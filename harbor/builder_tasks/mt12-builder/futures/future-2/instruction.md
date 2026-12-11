# Future 2 — `from_mapping` converts nested models inside containers

The canonical app's `from_mapping(cls, mapping, *, encoded=False, strict=False)`
converts a value recursively only when its field is annotated *directly* with a
dataclass class and the value is a mapping (round 16). Models held in
`list[Child]`, `dict[str, Child]` or `Child | None` fields are passed through as raw
mappings. This future extends that one conversion step; no new function is added.

## Required behavior

For a field value being read by `from_mapping`, the field's annotation decides how
nested mappings are converted (every nested conversion uses the **same** `encoded`
and `strict` settings as the outer call):

- `Child` (a dataclass class): unchanged from round 16. A mapping value is converted
  with `from_mapping(Child, value, ...)`; any other value passes through unchanged.
- `list[T]`: when the value is a `list`, the result is a **new** list in which every
  element is converted according to `T`. A value that is not a `list` passes
  through unchanged.
- `dict[str, T]`: when the value is a mapping, the result is a **new** `dict` with
  the same keys in the same order whose values are converted according to `T`.
  Any other value passes through unchanged.
- `T | None` / `typing.Optional[T]`: `None` stays `None`; any other value is converted
  according to `T`. A union with more than one non-`None` branch is not converted.
- `T` may itself be one of these shapes (for example `list[Child | None]` or
  `dict[str, list[Child]]`).
- A field whose annotation contains no dataclass class (`list[str]`, `dict[str, int]`,
  `int`, ...) is passed through by identity, exactly as before: the supplied list or
  dict object is the one stored on the model.
- Elements or values that do not match the shape of their annotation (for example a
  string inside `list[Child]`) are kept unchanged; the caller's input containers are
  never mutated.
- `strict=True` now reaches every nested conversion: an unexpected key inside any
  nested mapping, at any depth and in any of the shapes above, raises `ValueError`
  (a direct nested model included). With `strict=False` unknown nested keys are
  ignored as in round 15.
- `encoded=True` selects encoded names at every level, using each nested model's own
  aliases (metadata and `wire` rename styles).

## Errors

Missing required fields and alias collisions inside a nested mapping raise
`ValueError`, as they already do for a direct nested model. A non-mapping outer
input still raises `TypeError`.

## Regression scope

Unchanged canonical behavior: `from_mapping` on flat models, round 16 direct nested
conversion, `missing_required`, `unexpected_fields`, `defaulted_fields`, `asdict`
(round-trip with the converted result), `fields`, schema and pointer helpers.
