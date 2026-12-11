# Future 5 — Router.dispatch_decision

The canonical app ships the ordered ASGI router in `router.py`. Serving a
request decides one of five outcomes: dispatch to the first accepting route
(`HEAD` implicit for `GET`), an implicit `OPTIONS` `204` with `Allow`, a `405`
with the sorted `Allow` union, a trailing-slash `307`, or the `404`. This change
adds exactly one capability: asking the router for that decision without serving
a request.

## Required behavior

`Router.dispatch_decision(method, path)` takes a request method string and a
request path (no query string) and returns a new dictionary describing what
`Router.__call__` would do for that method and path. `method` is normalized to
upper case exactly as dispatch does. `path` is the same value dispatch reads from
`scope["path"]`. The dictionary always has a `"kind"` key and exactly these other
keys:

- `{"kind": "match", "route": <Route>, "path_params": {...}}`: the first route
  in declaration order that matches the path and accepts the method (including
  implicit `HEAD`); `route` is that very `Route` object and `path_params` is a
  dictionary of the converted parameters the endpoint would receive (an empty
  dictionary for a route without parameters).
- `{"kind": "options", "allow": [...]}`: the implicit `OPTIONS` reply;
  `allow` is the sorted list of method strings that the `204` `Allow` header
  would contain (including implicit `HEAD`).
- `{"kind": "method_not_allowed", "allow": [...]}`: the `405` case, with the
  sorted list that the `Allow` header would contain.
- `{"kind": "redirect", "location": "..."}`: the trailing-slash redirect;
  `location` is the alternate path (path only, no query string). It follows the
  router's `redirect_slashes` setting and the same alternate-path acceptance rule
  as dispatch.
- `{"kind": "not_found"}`.

`dispatch_decision` must agree with serving: for every method and path, `kind`
and its details correspond to the status (`200` dispatch, `204`, `405`, `307`,
`404`), the `Allow` header, the `Location` and the endpoint and `path_params` of
the real request. It never calls an endpoint, never mutates the router, and
returns fresh dictionaries and lists on every call. Paths produced by `url_for`
and `url_batch` resolve to the route they were generated from.

## Errors

`method` or `path` that is not a `str` raises `TypeError`; a `path` that does not
start with `"/"` raises `ValueError`. Serving, URL generation and their errors
are unchanged.

## Regression scope

Route ordering, converters, method negotiation and `OPTIONS`, trailing-slash
redirects, 404 behavior, `url_for` and `url_batch` are unchanged;
`Router.__call__` keeps its canonical responses.
