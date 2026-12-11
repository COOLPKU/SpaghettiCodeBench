# Future 3: blank values as missing

The completed canonical `wsgibound` package in `/app` treats an empty string as
a present value (`?a=` gives `""`), through `get_param`, `get_param_list`,
`get_params` (including `partial=True` presence and unknown-key rejection) and
`bind_params`. Forms often submit blank fields that should count as absent.

## Delta

Accept one new option `blank_as_missing` (default `False`):

```python
Request.get_param(name, ..., blank_as_missing=False)
Request.get_param_list(name, ..., blank_as_missing=False)
Request.get_params(schema)    # schema field option {"blank_as_missing": bool}
Request.bind_params(schema)   # same schema option
```

## Observable contract

- With `False` nothing changes: a blank value is a present value everywhere.
- With `True`, a raw selected value equal to the empty string `""` is treated as
  if it were not there, for every source (`query`, `form`, `cookie`, `header`,
  `json`). Blank values are removed from the values of a key before anything
  else happens, so for a scalar the first non-blank value is chosen, and a key
  whose values are all blank is absent.
- Absence then follows the published rules: alias fallback and the next source
  of an ordered `source` are tried, then `default` is returned or `BadRequest`
  is raised for `required=True`. Blank values never reach `normalize`, `type`,
  `choices`, bounds or validators.
- List extraction drops blank items before `separator` splitting; empty
  segments produced by splitting stay as published. When every item is blank
  the list is absent: the default is returned, `required` raises `BadRequest`
  and `min_items`/`max_items` are not applied.
- In `get_params`/`bind_params` the option is a schema field option and works
  for scalar and `many` fields. With `partial=True` a field whose values are all
  blank counts as absent and is omitted even when `required`. `unknown="raise"`
  still treats a blank key that is declared as known and an undeclared blank key
  as unknown. `bind_params` stores the result as before, namespace handling and
  "nothing is published on error" are unchanged.
- The returned mapping keeps schema order.

## Errors

A value other than a `bool` for `blank_as_missing` raises `ValueError` before
request data is consulted (also for absent parameters), for both getters and
for a schema field of `get_params`/`bind_params` (non-partial).

## Regression scope

Defaults, required handling, conversion order, cardinality, aliases, sources,
partial and unknown handling and binding for calls that do not use the option
stay unchanged.
