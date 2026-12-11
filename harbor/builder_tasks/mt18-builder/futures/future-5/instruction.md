# Checked unstructure

The canonical `recordcraft` product's `structure` enforces exact scalar types
and record shapes on input, while the published rounds do not say whether
`unstructure` checks field values: a record built in code with `Sample("x")`
for an `int` field is not required to be rejected on the way out. Callers that
serialize hand-built records want an explicit, opt-in check that applies the
same rules as `structure`.

## Requirement

Add an optional keyword-only argument: `unstructure(instance, validate=False)`.
Calling `unstructure(instance)` or `unstructure(instance, validate=False)` on a
valid record behaves exactly as before; what an unvalidated call does with an
invalid value is not part of this requirement.

With `validate=True`, every declared field value of the record is checked with
the same rules `structure` applies to the corresponding input value, and the
first failure (in field declaration order) raises `StructureError`. The error
carries the same `message` that `structure` raises for that same bad value, and
a `path` that starts with the field's **external key** (the alias when
`__aliases__` renames the field):

- `int`, `str`, `bool` and `float` annotated fields require the exact type;
- `object` annotated fields accept any value;
- a field annotated with another dataclass requires a dataclass **instance**:
  anything else raises `StructureError("value must be a dataclass instance")`
  with `path == (external_key,)`; an instance is validated recursively and its
  errors are prefixed with the containing key (e.g. `("address", "zip")`);
- an annotation outside the supported set raises the same
  `"unsupported field type"` error that `structure` raises, at `(external_key,)`;
- a dataclass instance held in an `object` annotated field is validated
  recursively as well, with the containing key as path prefix.

For a tagged wrapper (class with `__variants__`), `validate=True` also
validates the selected variant payload record and prefixes its errors with the
configured payload key, exactly as `structure` prefixes payload errors.

## Observable contract

- When validation passes, the returned mapping is identical to the unvalidated
  output.
- The root value is still required to be a dataclass instance
  (`"value must be a dataclass instance"`, `path == ()`), validated or not.
- `validate=True` never mutates the instance and never returns a partial result.

## Regression scope

Unchanged: `unstructure` output for valid records (aliases, nested records,
default factories, tagged wrappers), `structure` and its errors, and the
inspection helpers.
