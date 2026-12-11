# Future 2 — implicit method policy

The canonical app ships the ordered ASGI router in `router.py`: `Router`, `Route`,
`NoMatchFound`, ordered dispatch, method negotiation with `405` and an `Allow`
header, an implicit `HEAD` for routes that declare `GET` (dispatched with the
body suppressed and advertised in `Allow`), an implicit `OPTIONS` reply
(`204` with `Allow`) for known paths, trailing-slash `307` redirects, and
`url_for`/`url_batch`. This change adds exactly one capability: switches for
the two implicit method behaviors.

## Required behavior

`Router(routes=(), *, redirect_slashes=True, implicit_head=True,
implicit_options=True)` gains two keywords. Both default to `True`, which is the
canonical41 behavior.

`implicit_head=False`:

- No route accepts `HEAD` unless it lists `"HEAD"` in its `methods`. A `HEAD`
  request to a path whose routes do not declare it is a method miss: `405`, the
  endpoint is not called.
- `HEAD` is never added to an `Allow` value. This applies to the `Allow` header
  of `405` responses and of `OPTIONS` replies, for every route (for example a
  default `GET` route advertises only `GET`).
- A route that explicitly declares `HEAD` still dispatches it (body empty) and
  advertises it.
- The trailing-slash alternate check uses the same acceptance rule: a `HEAD`
  request whose only alternate-path route would have accepted `HEAD` implicitly
  does not get a `307`; it ends as `404`. `GET` and other methods redirect as
  before.

`implicit_options=False`:

- An `OPTIONS` request to a path that matches routes but no route declaring
  `"OPTIONS"` is a method miss: `405` with the same sorted `Allow` union the
  `204` reply would have carried (still subject to `implicit_head`), and no
  endpoint call. A route that declares `"OPTIONS"` is dispatched normally.
- `OPTIONS` to a path no route matches is still the usual `404` (or `307` rule
  as before).

With `implicit_head=True` and `implicit_options=True` every response is exactly
as at canonical41. The two switches are independent.

## Errors

A value of either keyword that is not a `bool` (including `None`, `0`, `1`,
strings) raises `TypeError` at construction. Dispatch errors, `NoMatchFound` and
URL generation are unchanged.

## Regression scope

Route ordering, converters, `path_params`, the sorted `Allow` union across
sibling routes, `OPTIONS` with explicit routes, trailing-slash redirects for
non-`HEAD` methods, `url_for` and `url_batch` are unchanged.
