# Future 2 — Freeze a registry

`routekit` is complete (rounds 1–41). An `OperationRegistry` is mutated through
four entry points — `register`, the `operation(...)` decorator,
`register_module` and `unregister` — and read through `resolve`,
`resolve_operation`, `operation_ids` and every `Controller` dispatch method.

Add exactly one capability: a registry can be **frozen** so that its set of
operations can no longer change, while everything that only reads it keeps
working.

## API

```python
OperationRegistry.freeze() -> None
OperationRegistry.frozen -> bool
```

## Contract

- A new registry has `frozen == False`. `freeze()` returns `None` and makes
  `frozen` `True`. Freezing is permanent and idempotent: there is no unfreeze,
  and freezing a frozen registry is not an error. Registries are independent.
- On a frozen registry, `register`, the `operation(id)` decorator (when it is
  applied to a function), `register_module` and `unregister` raise
  `RuntimeError` and change nothing.
- The frozen check comes first. On a frozen registry the `RuntimeError` is raised
  even when the call would otherwise have failed with `ValueError`
  (invalid id, non-callable, duplicate id) or `LookupError` (unknown id on
  `unregister`), and `register_module` raises it even for a module without
  public callables.
- After a rejected call, `operation_ids` and the stored callables are exactly what
  they were; `resolve` of existing ids still returns the same callables.
- Reads are unaffected: `resolve`, `resolve_operation` (including its
  `LookupError` for unknown ids), `operation_ids`, and
  `Controller.dispatch`, `dispatch_response` and `dispatch_request` on a
  controller that uses the frozen registry behave as before. `Controller.add_route`
  is about routes, not operations, and is unaffected.
- Mutations made before `freeze()` stay in effect.
- An unfrozen registry behaves exactly as in round 41.

## Regression scope

Registration, duplicate-id rejection, decoration, `register_module` return
values, `operation_ids` ordering, `unregister` return values, plain resolution,
dispatch, route registration and response adaptation are unchanged for an
unfrozen registry.

## Test

`tests/run.sh` runs from the candidate `app` directory. It is table-driven over
the four mutation entry points (success, duplicate, invalid and unknown-id
variants), checks the `RuntimeError`-before-everything-else precedence and that
a rejected call leaves the registry untouched, checks freezing after earlier
mutations, and checks that resolution, record resolution and all three
controller dispatch paths still work on a frozen registry.
