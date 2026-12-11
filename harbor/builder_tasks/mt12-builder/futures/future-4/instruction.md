# Future 4 — `schema_leaf_paths`

The canonical app ships `json_schema` (nested models through `$defs`, bounded
recursion), `resolve_pointer`, and `validate_local_refs`. This future adds one
read-only listing built from the projected schema and the existing resolver.

## Required behavior

```python
fieldwire.schema_leaf_paths(type_or_instance) -> tuple[str, ...]
```

- Projects the model with canonical `json_schema(cls)` and returns encoded,
  dotted leaf paths in document order.
- When walking an object's `properties`, extend the path with the defining
  class's `encode_name` for that field plus `.`. Aliases therefore come from
  metadata and rename styles, not the raw schema keys (which stay Python names).
- A local `$ref` (`#/...`) is followed inside the same document; the referenced
  definition is attributed to the dataclass whose name it uses. A reference
  already being expanded on the current chain contributes nothing, so recursive
  models terminate.
- An array schema recurses into `items` without adding a path segment, so
  `list[Child]` yields one path per child field.
- An object schema with `additionalProperties` recurses with a `*` segment, so
  `dict[str, int]` yields `<path>.*` and `dict[str, Child]` yields
  `<path>.*.<child field>`.
- An `anyOf` expands each concrete branch; a branch that is exactly
  `{"type": "null"}` is skipped when other branches exist. A path produced more
  than once is emitted once, at its first occurrence.
- A leaf is a schema with none of `properties`, `$ref`, `items`,
  `additionalProperties`, or `anyOf` (scalars, enums, free-form values).

## Errors

`TypeError` for non-dataclass input. An unsupported field annotation propagates
the canonical `ValueError` whose message names the offending field.

## Regression scope

Unchanged canonical behavior: `json_schema` output (including `$defs`,
`additionalProperties`, and recursion), `resolve_pointer` and the other pointer
helpers, and `validate_local_refs`.
