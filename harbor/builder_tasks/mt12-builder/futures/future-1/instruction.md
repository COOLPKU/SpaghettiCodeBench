# Future 1 — `omit_defaults` for every instance-to-dict reader

The canonical app reads a model instance into a dictionary in three ways:
`asdict_shallow` (Python names, original value identities), `asdict_encoded_shallow`
(encoded names, original value identities) and `asdict` (Python names, nested models,
lists/tuples and mappings converted recursively to new plain containers). This future
adds one policy that all three must honor identically.

## Required behavior

```python
fieldwire.asdict_shallow(instance, *, omit_defaults=False)
fieldwire.asdict_encoded_shallow(instance, *, omit_defaults=False)
fieldwire.asdict(instance, *, omit_defaults=False)
```

- `omit_defaults=False` (the default) keeps every published behavior unchanged.
- With `omit_defaults=True`, a field is left out of the result when it has a
  **literal** default (`FieldInfo.default` is not `dataclasses.MISSING`) and the
  instance's current value is `==` to that default. Equality, not identity, decides.
- A required field is never omitted. A field declared with `default_factory` is never
  omitted (not even when it holds an empty container) and the factory is never called.
- Remaining entries keep declaration order and the same keys as without the option:
  Python names for `asdict_shallow` and `asdict`, encoded names for
  `asdict_encoded_shallow` (metadata aliases and `wire` rename styles).
- The two shallow readers still return the original value objects (identity kept).
- `asdict` applies the same rule at every level it already converts: nested model
  values, and models inside lists, tuples and mapping values. The fields of nested
  models are filtered with their own defaults.
- The instance is never mutated. The option is keyword-only.

## Errors

A class or a non-model still raises `TypeError` from all three functions, with or
without `omit_defaults`.

## Regression scope

Unchanged canonical behavior: shallow identity, `asdict` container conversion and
freshness, `fields`/`FieldInfo`, `from_mapping`, schema and pointer helpers.
