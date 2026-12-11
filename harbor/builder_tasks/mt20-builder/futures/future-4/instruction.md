# Future 4 — Dry-run dispatch

`routekit` is complete (rounds 1–41). Every controller dispatch path runs the
same pipeline: check the optional `method` against the route (`LookupError`),
resolve the route's operation (`LookupError`), bind path, query and body values
(`KeyError` for a missing declared path value), validate them against the
signature (`TypeError`), then invoke the operation. `dispatch_response` adapts
the result and `dispatch_request` selects the route by exact path and method.

Add exactly one capability: a **dry run** that performs every step up to, but
not including, the invocation, and reports what would be called.

## API

```python
Controller.dispatch(route, *, method=None, path=None, query=None, body=None, dry_run=False)
Controller.dispatch_response(route, **request)             # request may contain dry_run
Controller.dispatch_request(path, method, **request)       # request may contain dry_run
```

## Contract

- `dry_run=True` makes each of the three methods return a plain `dict` with
  exactly two keys and perform no invocation:
  - `'operation_id'`: the id that was resolved, i.e. a dotted route id as
    given, or `'<controller_module>.<operation_id>'` for a bare route id;
  - `'arguments'`: a new `dict` holding the bound, validated keyword arguments the
    operation would have been called with (precedence query < body < path as
    before). Changing it never affects later calls.
- A dry run never invokes the operation and never calls the response adapter;
  `dispatch_response(..., dry_run=True)` and `dispatch_request(..., dry_run=True)`
  return that same `dict`, not a `Response`.
- A dry run fails exactly like the real call: the same exception type is raised
  by the same checks in the same order, for a `method` mismatch, an unknown
  operation, an unknown route in `dispatch_request`, a missing declared path
  value, and a missing or unexpected argument name.
- `dry_run=False` (the default) is exactly the canonical behavior, including
  the raw return of `dispatch`, adaptation in `dispatch_response` /
  `dispatch_request` and invocation of the operation.
- The caller's `path`, `query` and `body` mappings are not mutated.

## Regression scope

Route registration, `routes` ordering, method matching, qualification of bare
ids by `controller_module`, parameter binding, adapters and normal dispatch
results are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven over
`dispatch`, `dispatch_response` and `dispatch_request`: the dry-run result for
bare and dotted route ids with all three request sources, that nothing was
invoked or adapted, that every failure mode matches the real call, that the
returned arguments are independent, and that ordinary dispatch with and without
`dry_run=False` is unchanged.
