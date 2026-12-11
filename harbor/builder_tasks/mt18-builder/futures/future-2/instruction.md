# Required-even-with-default policy

The canonical `recordcraft` product treats a dataclass field that declares a
default or a default factory as optional in the input mapping: when its key is
absent the constructor supplies the default. `required_keys(cls)` and
`defaulted_keys(cls)` report that split. Callers consuming strict wire formats
need a way to demand that specific defaulted fields are always sent, without
removing the defaults from the Python class.

## Requirement

Allow a record class to declare `__required__ = ("style", ...)`, a tuple or
list of **Python field names** (not external aliases). Every listed field must
be present in the input mapping even though it declares a default or default
factory.

- `structure` raises `StructureError("missing required field", (external_key,))`
  when a listed field's external key is absent, exactly like a field with no
  default (the key is the alias when `__aliases__` renames the field). When the
  key is present the value is checked and used as usual.
- `required_keys(cls)` includes the external key of every listed field, and
  `defaulted_keys(cls)` no longer includes it. Both keep declaration order and
  alias renaming; a listed field that has no default is reported once, as
  required, as before.
- The declaration is validated before any field is processed, by `structure`,
  `required_keys` and `defaulted_keys` alike:
  - a bare string, a non-tuple/list, or a sequence containing a non-`str`
    raises `StructureError("__required__ must be a tuple of field names")`
    with `path == ()`;
  - a name that is not a declared `init` field of the record raises
    `StructureError("__required__ names unknown field")` with `path == ()`.
- Only the class being converted is consulted: a nested record uses its own
  `__required__`, and a tagged-union payload variant uses its own. A tagged
  wrapper class (one with `__variants__`) is converted by the tagged path and
  its own `__required__` is not consulted.

## Observable contract

- The policy changes only input requirements and inspection: dataclass defaults
  still apply when the class is constructed directly, and `unstructure` output
  is unchanged.
- Error paths for nested and tagged-union failures keep the usual prefixes
  (e.g. `("label", "style")`, `("value", "c")`).
- A record without `__required__` behaves exactly as before.

## Regression scope

Unchanged: missing-field message/path for fields without defaults, unknown-key
rejection, exact scalar checks, defaults and default factories for unlisted
fields, `__aliases__`, nested records, tagged unions, mapping subclasses as
input, non-mutation of inputs, `unstructure`, and `field_names`/`field_types`.
