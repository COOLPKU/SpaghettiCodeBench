# Future 5 — Route serialization

`routekit` is complete (rounds 1–41). A `Route` normalizes its method and path
parameters and rejects duplicate or undeclared path parameters;
`Controller.add_route` rejects a duplicate `(path, method)` with `ValueError`;
`Controller.routes` is the tuple of routes sorted by `(path, method)`; and
`dispatch_request` selects a route by exact path and method.

Add exactly one capability: routes can be written out as plain data and loaded
back, through the same validation as hand-built routes.

## API

```python
Route.to_dict() -> dict
Route.from_dict(data) -> Route                      # classmethod
Controller.export_routes() -> list[dict]
Controller.load_routes(items) -> int
```

## Contract

- `Route.to_dict()` returns a new `dict` with exactly the keys `'path'`,
  `'method'`, `'operation_id'`, `'controller_module'` and `'path_parameters'`.
  `method` is the normalized (upper-case) method and `path_parameters` is a
  new `list` of the declared names (an empty list when none). Mutating the
  result never changes the route.
- `Route.from_dict(data)` builds a route from such a mapping. The four fields
  `path`, `method`, `operation_id`, `controller_module` are required;
  `path_parameters` is optional and defaults to empty and may be any list or
  tuple of names. The result is exactly what `Route(...)` with the same values
  would produce, with the same normalization, so
  `Route.from_dict(route.to_dict()) == route`. A non-mapping argument, a missing
  required field, or an unknown key raises `ValueError`; the validation errors
  of `Route(...)` (duplicate parameter names, a declared parameter missing from
  the path) are raised as `ValueError` as well. The input mapping is never
  mutated.
- `Controller.export_routes()` returns a new list of `to_dict()` results in the
  order of `Controller.routes`, i.e. sorted by `(path, method)` independent of
  insertion order; an empty controller gives `[]`.
- `Controller.load_routes(items)` takes an iterable of mappings, builds each one
  with `Route.from_dict`, registers them with the same duplicate rule as
  `add_route` (an existing route, or an earlier item of the same call, with the
  same path and normalized method is a duplicate), and returns the number of
  routes added. It is all or nothing: if any item is invalid or duplicates a
  route, `ValueError` is raised and the controller is exactly as before, so
  none of the other items of that call can be dispatched. Routes already in the
  controller stay. Loaded routes behave like any other route in
  `routes`, `dispatch` and `dispatch_request`.
- Consequently `fresh.load_routes(controller.export_routes())` makes
  `fresh.routes == controller.routes`.

## Regression scope

`Route` construction and immutability, `add_route` and its duplicate rejection,
`routes` ordering, dispatch, adapters and parameter binding are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It checks the exact
`to_dict` shape and its independence from the route, `from_dict` normalization
and all its `ValueError` cases, export ordering and round trip into a fresh
controller followed by dispatch, loading into a populated controller, and the
all-or-nothing behavior for duplicate, invalid, missing-field and unknown-field
payloads.
