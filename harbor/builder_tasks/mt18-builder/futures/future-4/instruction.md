# Omit default-valued fields when unstructuring

The canonical `recordcraft` product's `unstructure` emits every declared field
of a record, including fields whose value is just the dataclass default or the
result of the default factory. Callers writing compact payloads need those
fields trimmed, as long as `structure` can still rebuild the identical record.

## Requirement

Allow a record class to declare `__omit_defaults__ = True`. When it is `True`,
`unstructure` leaves out every field of that class that declares a default or a
`default_factory` and whose current value compares equal (`==`) to that
default. For a `default_factory` field the factory is called once and its result
is the default to compare against. Every other field is emitted as before,
using its alias as the external key when `__aliases__` renames it. A field with
neither default nor factory is always emitted.

`__omit_defaults__` must be a `bool` (`True` or `False`). Any other value
(for example `"yes"`, `1` or a list) makes `unstructure` raise
`StructureError("__omit_defaults__ must be a bool")` before producing output.
`False`, or no declaration, keeps the previous behavior exactly.

## Observable contract

- Each record class consults only its own declaration: a nested record is
  trimmed according to the nested class's `__omit_defaults__`, not the outer
  class's, and vice versa.
- Variant payload records inside a tagged wrapper (class with `__variants__`)
  are trimmed according to the payload class's own declaration; the wrapper's
  `__tag__` and `__payload__` keys are emitted as before and the wrapper class's
  own declaration is not consulted.
- Round trip: for a valid record `x` of class `C`,
  `structure(unstructure(x), C) == x`, including nested and tagged records.
- Neither the instance nor any default value is mutated.
- A field whose value differs from its default is emitted unchanged.

## Regression scope

Unchanged: non-trimmed `unstructure` output (aliases, nested records, tagged
wrappers, default factories), `unstructure` errors for non-record values
(`"value must be a dataclass instance"`), `structure`, `__aliases__`, and the
inspection helpers.
