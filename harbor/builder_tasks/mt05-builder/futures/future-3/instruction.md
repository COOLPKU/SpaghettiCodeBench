# Future 3 — case-insensitive route matching

The canonical app ships the ordered ASGI router in `router.py`: `Router`, `Route`,
`NoMatchFound`, static and `{name:int}` path dispatch in declaration order with
exact string comparison, method negotiation with `405`/`OPTIONS`,
trailing-slash `307` redirects, and `url_for`/`url_batch`. This change adds
exactly one capability: an opt-in case-insensitive matching mode.

## Required behavior

`Router(routes=(), *, redirect_slashes=True, case_sensitive=True)` gains a
`case_sensitive` keyword. `True` (the default) is the canonical41 behavior.

With `case_sensitive=False`:

- The literal text of every route path is compared with the request path
  case-insensitively. A route declared as `"/Users/{user_id}"` matches
  `"/users/Ann"` and `"/USERS/ANN"`.
- `path_params` are never changed: values are exactly as written in the request
  (`"Ann"`, `"ANN"`), keys are exactly as declared, and `{n:int}` still accepts
  digits only.
- Declaration-order first match is unchanged: a case-insensitive match against an
  earlier route wins over a later route that matches the exact spelling.
- Every dispatch outcome uses the same comparison: normal dispatch, `HEAD`,
  `405` and its `Allow` union (a method miss on a path spelled in a different
  case), the `204` `OPTIONS` reply, and the trailing-slash alternate check.
- A `307` redirect for a path that differs only by a trailing slash keeps the
  request's own spelling: `Location` is the request path with the slash added or
  removed (for example `"/DoCs"` redirects to `"/DoCs/"`), followed by the
  original query string as before. With `redirect_slashes=False` there are no
  redirects.
- URL generation is unchanged: `url_for` and `url_batch` output uses the case
  the route was declared with, and the generated paths are served by the
  case-insensitive router. Route *names* remain case-sensitive.

With `case_sensitive=True` a path that differs from the declaration only by case
does not match, produces no `405`/`204`, and is never redirected.

## Errors

A `case_sensitive` value that is not a `bool` (including `None`, `0`, `1`,
strings) raises `TypeError` at construction. `NoMatchFound` and all other
errors are unchanged.

## Regression scope

Route ordering, converters, method negotiation, `OPTIONS`, trailing-slash
redirect semantics, and every `url_for` / `url_batch` option are unchanged.
