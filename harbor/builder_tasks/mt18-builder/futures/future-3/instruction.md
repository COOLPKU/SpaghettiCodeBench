# Per-field input converters

The canonical `recordcraft` product applies exact scalar typing: a field
annotated `float` accepts only an actual `float` (`type(value) is float`), so a
JSON-style string such as `"3.5"` is rejected with
`StructureError("expected float", (key,))`.

## Requirement

Allow a record class to declare `__converters__ = {"score": float}`. For each
declared field name present in that mapping, call the converter on the raw
input value *before* the field's usual nested/exact-type check, then check the
converted value exactly as before. `__converters__` keys are declared dataclass
field names, not external aliases.

## Observable contract

- Only fields named in `__converters__` are converted; every other field keeps
  the canonical exact-type behaviour.
- The converted result must still satisfy the field's exact check. For
  `score: float` with converter `float`, input `"3.5"` yields `3.5`; input
  `"abc"` makes the converter raise and is reported as
  `StructureError("converter failed", (key,))`.
- A converter that succeeds but returns the wrong exact type is rejected by the
  ordinary type check with its ordinary message (`expected int`, ...).
- Converters run for nested records and for fields reached through aliases;
  the reported path keeps the usual alias/external key.
- `__converters__` must be a mapping whose values are callable. Otherwise
  `StructureError("converters must map field names to callables")` is raised
  with `path == ()`.
- Values that already satisfy the exact type are still passed through the
  converter exactly once (no double conversion).

## Regression scope

Unchanged: exact `int`/`str`/`bool`/`float` checks for unconverted fields,
`object` passthrough, unknown-key and missing-field errors, defaults, nested
record paths, tagged unions, `unstructure`, and the inspection helpers.
