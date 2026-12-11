# Future 5: collecting every schema error

The completed canonical `wsgibound` package in `/app` binds a schema through
`Request.get_params` and `Request.bind_params`; the first invalid field raises
`BadRequest` and hides every later problem.

## Delta

Accept one new keyword on both methods:

```python
Request.get_params(schema, *, partial=False, unknown="ignore", on_error="raise")
Request.bind_params(schema, *, partial=False, unknown="ignore", namespace=None, on_error="raise")
```

## Observable contract

- `on_error="raise"` (the default) keeps the published behavior.
- With `on_error="collect"` every field is processed in schema order. A
  `BadRequest` raised while extracting a field (missing required value, invalid
  or rejected value, choices, bounds, validators, cardinality, scalar or `many`,
  any source) is recorded for that field and processing continues. If at least
  one field failed, a single `BadRequest` with status `400` is raised
  afterwards. Its attribute `errors` is a `dict` mapping each failing field name
  to a non-empty `str` message, in schema order, containing only failing fields.
- If no field failed the result is exactly the normal result (schema order,
  defaults, `partial=True` omission of absent fields).
- `partial=True` still skips absent fields; present invalid ones are collected.
- `unknown="raise"` is unchanged: it runs first and raises its own `BadRequest`
  before any extraction.
- `bind_params` forwards the option. On failure nothing is published:
  `request.params` stays as it was, with or without `namespace`.

## Errors

- `on_error` other than the strings `"raise"` and `"collect"` raises
  `ValueError` before any extraction.
- Configuration errors (`ValueError` such as an unknown schema option) and any
  exception that is not `BadRequest` (for example an error raised by a
  validator) propagate immediately and are never collected.

## Regression scope

Schema options, source ordering, aliases, `many`, `partial`, `unknown`,
`bind_params` replacement and namespace semantics and atomic publication stay
unchanged for calls that do not pass `on_error="collect"`.
