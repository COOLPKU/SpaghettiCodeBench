# Future 5 — a second `http.response.start` is a protocol error in every middleware

The canonical app ships the stdlib-only ASGI middleware slice in
`edgeflow/__init__.py`: `HeadersMiddleware`, `CORSMiddleware`,
`GZipMiddleware`, `BodyLimitMiddleware`/`BodyTooLarge` and
`ExceptionMiddleware`. An ASGI application must send exactly one
`http.response.start` per request, but the middlewares do not check that:
depending on the middleware a second start is forwarded to the client,
silently replaces the buffered first one, or is shaped like a normal response.
This change adds exactly one capability: every middleware enforces the
single-start rule for the application it wraps.

## Required behavior

For an HTTP request handled by any of the five middlewares (the wrapped app is
called with the `send` callable the middleware provides), if the app sends a
second `http.response.start` message for that same request:

- the `await send(message)` of the second start raises `RuntimeError` inside
  the app, and
- the second start is not forwarded to the client (it is also not buffered or
  merged: for `GZipMiddleware` the status and headers of the first start stay
  authoritative).

The rule is the same on every path through each middleware: gzip and
non-gzip clients for `GZipMiddleware`, allowed and unlisted origins for
`CORSMiddleware`, and requests of `BodyLimitMiddleware` and
`ExceptionMiddleware` that never fail. If the app lets the `RuntimeError`
escape, it propagates out of the middleware unchanged (`ExceptionMiddleware`
does not convert it: the response has already started). If the app catches it
and carries on, the first response completes exactly as it would have without
the second start (header shaping, CORS headers, compression, and so on).

The state is per request: one middleware instance can serve any number of
requests, concurrently or one after another, and each is allowed its own
single `http.response.start`. In a stack of middlewares the `RuntimeError`
reaches the app at the bottom of the stack; a correct single-start app is never affected.
Non-HTTP scopes keep their published behavior and are not checked.

## Errors

`RuntimeError` is raised from the app's `send` call for the second and any
further `http.response.start`; no other new error paths. Response bodies are
not counted or limited by this change.

## Regression scope

Published behavior for correct single-start apps, including propagation of an
exception after the response start (round 40), non-HTTP passthrough (round
41), preflight handling that never calls the app, and every constructor
argument, is unchanged.
