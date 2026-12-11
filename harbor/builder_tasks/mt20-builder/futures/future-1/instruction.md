# Future 1 — Lookup failures name the operation id

`routekit` is complete (rounds 1–41). Operations are looked up in several places:
`OperationRegistry.resolve` / `unregister` / `resolve_operation`, the fixture
helpers `resolve_from_fixtures`, `resolve_callable`, `resolve_many`,
`resolve_operation`, `resolve_relative`, and `Controller.dispatch`,
`dispatch_response` and `dispatch_request`. They already raise `LookupError`,
`ModuleNotFoundError` and `TypeError` for an unknown id, a missing module or
attribute, and a non-callable target.

Add exactly one capability: every such lookup failure tells the caller **which
operation id failed**, in the same way at every entry point.

## API

Each exception listed below gains a public attribute:

```python
error.operation_id -> str      # the fully qualified id that was looked up
```

## Contract

- The attribute is set on the failures these entry points already raise for the
  lookup itself:
  - `LookupError` for an unknown registry id (`OperationRegistry.resolve`,
    `unregister`, `resolve_operation`) or a missing module attribute;
  - `ModuleNotFoundError` for a module that is not in the supplied fixtures or
    not an allow-listed standard module;
  - `TypeError` for a resolved value that is not callable.
- `operation_id` is the id that was actually looked up, after qualification:
  a bare `OperationRegistry.resolve('x')` id stays `'x'`; a record with
  `router_controller` is reported as `'<controller>.<id>'`; a route's bare
  operation id is reported as `'<controller_module>.<id>'` while a dotted route
  id is reported unchanged; `resolve_relative` reports the id produced by
  `qualify_relative`.
- `Controller.dispatch`, `dispatch_response` and `dispatch_request` report the
  id of the operation that could not be resolved. A configured response adapter
  is still not called and no handler runs.
- Exception types, their relationships and the order in which checks run do not
  change. Each raised exception carries its own value; one failure never leaks
  its id into a later one. Nothing is mutated, in particular the supplied fixture
  mappings and operation records.
- Failures that are not lookups of an operation id keep their published
  behavior and need no attribute: an unknown route in `dispatch_request`, a
  `method` mismatch, `ValueError` for invalid ids or registrations, and
  `TypeError` for signature mismatches.

## Regression scope

Successful resolution, registration, duplicate rejection, `register_module`,
`operation_ids`, `unregister` return values, route handling, parameter binding
and response adaptation are unchanged.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven over
the registry, fixture and controller entry points listed above. For each
failure it checks the exception type and `operation_id`, that adapters and
handlers were not invoked, that unrelated failures (method mismatch, unknown
route, signature mismatch) keep their type, and that successful lookups still
return the registered callables.
