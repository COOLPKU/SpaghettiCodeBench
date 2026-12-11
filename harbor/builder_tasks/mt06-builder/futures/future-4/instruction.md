# Future 4 — headers on every response `ExceptionMiddleware` synthesizes

The canonical app ships the stdlib-only ASGI middleware slice in
`edgeflow/__init__.py`: `HeadersMiddleware`, `CORSMiddleware`,
`GZipMiddleware`, `BodyLimitMiddleware`/`BodyTooLarge` and
`ExceptionMiddleware`. `ExceptionMiddleware` synthesizes a response in three
ways: a handler from `handlers` (round 38), the built-in `ValueError` ->
`400 b"bad request"` conversion (round 36) and the built-in `BodyTooLarge` ->
`413 b"request body too large"` conversion (round 37). In every case the only
header it sends is `content-length`. This change adds exactly one capability:
a uniform way to attach headers to all synthesized responses.

## Required behavior

`ExceptionMiddleware(app, handlers=None, error_headers=())` accepts a new
keyword `error_headers`, a sequence of `(name, value)` string pairs.

- Every response synthesized by the middleware (handler response, built-in
  `400`, built-in `413`, whichever exception triggered it, including
  exceptions raised by wrapped `GZipMiddleware`, `BodyLimitMiddleware` or
  application code) carries these headers.
- The `http.response.start` headers are exactly: the `content-length` header
  (decimal length of the body, as before), then the `error_headers` pairs in
  the configured order, then any handler-supplied pairs (below). Names are
  lowercased and values encoded as latin-1, like every other configured header
  pair; repeated names are kept as separate pairs.
- A handler may return `(status, body)` as before, or `(status, body,
  headers)` where `headers` is a sequence of `(name, value)` string pairs or
  `None`. Handler pairs are appended after the `error_headers` pairs; a
  handler pair whose lowercase name equals a configured `error_headers` name
  replaces every configured pair of that name (the handler is more specific).
  Status, body and `content-length` handling is unchanged for 2-tuples.
- Headers are never added to responses the application itself produces, to
  exceptions that propagate (unhandled types, or any exception after
  `http.response.start` was sent), or to non-HTTP scopes.
- The configuration is not modified, and one middleware instance used for
  several requests gives each synthesized response exactly the same
  configured headers (nothing accumulates between requests).

## Errors

The name `content-length` (any case) is reserved because the middleware
computes it: configuring it in `error_headers` raises `ValueError` from the
constructor, and a handler returning it in its headers makes the middleware
call raise `ValueError` before anything is sent for that request. No other new
error paths.

## Regression scope

Status codes and bodies of handler/`400`/`413` responses, handler precedence
over built-ins, unhandled-exception propagation, propagation after response
start, non-HTTP passthrough, and the other four middlewares are unchanged.
