# Future 4: Router after-response hooks

The completed canonical `wsgibound` package in `/app` dispatches matched routes,
answers unmatched paths with 404 and wrong methods with 405, and keeps the
request context only around endpoint calls.

## Delta

Add one method to `Router`:

```python
Router.after_response(hook)
```

`hook` is `hook(request, response) -> Response`. The method registers it and
returns `hook` (so it can be used as a decorator).

## Observable contract

- Registered hooks run in registration order, each receiving the `Request` and
  the current `Response`, and the `Response` returned by the last hook is the
  one emitted. A hook may mutate its response or return a new one.
- Hooks apply to every response produced by `dispatch`: endpoint responses, the
  `404 Not Found` response and the `405 Method Not Allowed` response (which
  already carries its `Allow` header).
- While a hook runs, `current_request()` returns the request being dispatched,
  also for 404 and 405; afterwards the previous context is restored, so a hook
  may call `dispatch` on another router and the outer context is back after it.
- If the endpoint raises, or returns something that is not a `Response`, no hook
  runs and the published behavior applies (the exception propagates, `TypeError`
  for a bad return value, `start_response` not called, context restored).
- Hooks belong to their router; a hook registered later applies to later
  dispatches only.

## Errors

- `after_response` raises `ValueError` for a non-callable.
- An exception raised by a hook propagates unchanged, `start_response` is not
  called, and the request context is restored.
- A hook that returns anything other than a `Response` makes `dispatch` raise
  `TypeError` before `start_response` is called, with the context restored.

## Regression scope

Routers without hooks behave exactly as before: exact matching, 404/405 bodies,
`Allow` ordering, endpoint return validation, nested dispatch and context
cleanup after success or endpoint errors.
