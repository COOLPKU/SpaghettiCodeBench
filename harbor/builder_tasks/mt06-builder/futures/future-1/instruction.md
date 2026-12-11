# Future 1 — per-path opt-out for every middleware

The canonical app ships the stdlib-only ASGI middleware slice in
`edgeflow/__init__.py`: `HeadersMiddleware`, `CORSMiddleware`,
`GZipMiddleware`, `BodyLimitMiddleware`/`BodyTooLarge` and
`ExceptionMiddleware`. Today every HTTP request goes through every middleware
that wraps it. This change adds exactly one capability: a uniform
`skip_paths` option that lets selected request paths bypass a middleware.

## Required behavior

Each of the five middleware classes accepts a new keyword argument
`skip_paths=()` (keyword name `skip_paths`, default empty, last parameter):

- `HeadersMiddleware(app, additions=(), removals=(), replacements=(), append=(), request_additions=(), skip_paths=())`
- `CORSMiddleware(app, origins=(), methods=('GET',), headers=(), credentials=False, max_age=600, skip_paths=())`
- `GZipMiddleware(app, minimum_size=500, maximum_size=1000000, skip_paths=())`
- `BodyLimitMiddleware(app, limit, skip_paths=())`
- `ExceptionMiddleware(app, handlers=None, skip_paths=())`

An HTTP request whose `scope["path"]` is exactly equal (string equality,
case-sensitive, no prefix or pattern matching, no normalisation) to one of the
`skip_paths` entries is forwarded unchanged: the wrapped app is awaited with
the identical `scope`, `receive` and `send` objects the middleware received,
and the middleware does nothing else. Concretely, for a skipped path:

- `HeadersMiddleware` applies no request or response shaping at all
  (additions, removals, replacements, appends, trimming, sorting, invalid-name
  dropping and `request_additions` are all off).
- `CORSMiddleware` adds no CORS headers to responses and does not answer
  preflights itself: an `OPTIONS` request with `access-control-request-method`
  reaches the wrapped app.
- `GZipMiddleware` neither compresses nor enforces `maximum_size`.
- `BodyLimitMiddleware` enforces nothing: neither the declared
  `content-length` check nor the streaming byte count applies.
- `ExceptionMiddleware` converts nothing: every exception raised by the app
  propagates unchanged and no response is synthesised.

A scope without a `path` key is never skipped. Non-HTTP scopes keep their
published behavior. Every other path keeps the published behavior of the
middleware exactly as before.

## Errors

`skip_paths` must be a `list`, `tuple`, `set` or `frozenset` whose entries are
all `str` values starting with `/`. Anything else (a bare string, `bytes`, an
entry that is empty, lacks the leading `/`, or is not a `str`, a `None` or
other non-collection value) raises `ValueError` from the constructor, before
any request is processed. An empty collection is valid.

## Regression scope

All published behavior of the five middlewares for paths that are not skipped
(header shaping order and trimming, CORS allowlist, preflight validation,
`vary` handling, gzip thresholds and determinism, request body limits, error
conversion and handler precedence), non-HTTP scope passthrough, and
constructor validation of the existing parameters, is unchanged.
