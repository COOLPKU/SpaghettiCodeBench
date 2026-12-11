# Future 3 — Typed parameter binding

`routekit` is complete (rounds 1–41). `Controller.dispatch` binds a route's
query, body and path values with `bind_parameters`, checks the merged mapping
against the operation's signature with `validate_binding`, and calls the
operation with keyword arguments. `dispatch_response` and `dispatch_request`
reach the same pipeline. Today every value arrives exactly as supplied, so
string query values never become numbers.

Add exactly one capability: an opt-in conversion of string request values to
the numeric types the operation declares.

## API

```python
coerce_binding(function, values) -> dict
Controller(registry, adapter=None, coerce_types=False)
```

## Contract

- `coerce_binding(function, values)` returns a **new** dict with the same
  keys. For every name that is a parameter of `function` whose annotation is
  exactly `int` or exactly `float` and whose value is a `str`, the value is
  replaced by `int(value)` / `float(value)`. Everything else is passed through
  unchanged: non-`str` values (including `int`, `float`, `bool`, `None`),
  parameters annotated `str`, unannotated or otherwise annotated parameters,
  names that are not parameters (for instance those collected by `**kwargs`),
  and an empty mapping. The input mapping is never mutated. A string that
  `int()` or `float()` rejects raises `ValueError`. `coerce_binding` does not
  check the signature itself.
- `Controller(..., coerce_types=True)` applies `coerce_binding` in
  `dispatch` after the merged values have passed `validate_binding` and
  before the operation is called, so path, query and body values are all
  converted, and so are the values reaching the handler through
  `dispatch_response` and `dispatch_request`. The default (`coerce_types=False`)
  is exactly the canonical behavior: values reach the operation unchanged.
- A failed conversion raises `ValueError` before the operation is invoked and
  before any response adapter is called.
- Order of failures is unchanged and the conversion comes last: method mismatch
  (`LookupError`), unknown route or operation (`LookupError`), a missing
  declared path value (`KeyError`), and a missing or unexpected argument name
  (`TypeError`) are all reported before a conversion `ValueError`, even when
  another value could not be converted.
- The caller's `path`, `query` and `body` mappings are not mutated.

## Regression scope

Parameter source precedence (query < body < path), declared path parameters,
positional-only handling in `bind_arguments`, `validate_binding`, adapters and
the other controller behavior are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven
over `coerce_binding` and over `dispatch`, `dispatch_response` and
`dispatch_request` with path, query and body sources, dotted and bare route
ids, non-string values, `**kwargs` handlers and the default (off) mode. It
checks that handlers and adapters are not invoked on failure and that the
documented error types and precedence hold.
