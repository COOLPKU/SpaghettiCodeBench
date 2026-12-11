# Future 3 — one rule for reading incoming request headers

The canonical app ships the stdlib-only ASGI middleware slice in
`edgeflow/__init__.py`: `HeadersMiddleware`, `CORSMiddleware`,
`GZipMiddleware`, `BodyLimitMiddleware`/`BodyTooLarge` and
`ExceptionMiddleware`. Several of them read headers from the incoming
`scope["headers"]` list: `CORSMiddleware` (`origin`,
`access-control-request-method`, `access-control-request-headers`),
`GZipMiddleware` (`accept-encoding`), `BodyLimitMiddleware` (`content-length`)
and `HeadersMiddleware` (`request_additions` skips names that are already
present). Today each of them looks headers up in its own way. This change adds
exactly one capability: a single, uniform rule for reading incoming request
headers that every one of those places must follow.

## Required behavior

The incoming header list is a list of `(name, value)` byte pairs. Some servers
do not lowercase names, and a header may appear on several lines.

1. **Names are matched case-insensitively** everywhere above. `Origin`,
   `ORIGIN` and `origin` are the same header, and likewise for every other
   header read by these middlewares. This includes the "already present"
   check of `request_additions`: an incoming `X-Trace` suppresses the
   `request_additions` entry `x-trace`.
2. **Repeated headers follow these rules**, regardless of the order of the
   lines:
   - `accept-encoding`: the comma separated coding tokens of every line are
     considered together; the request accepts gzip if any line lists `gzip`
     (token comparison stays case-insensitive).
   - `content-length`: every line is examined; if any numeric value is larger
     than `limit`, `BodyTooLarge` is raised before the app is called (a
     non-numeric line is ignored, as before).
   - `access-control-request-headers`: the names from every line are
     validated together; the preflight is accepted only if all of them are
     configured in `headers`.
   - `origin`: more than one `origin` line is ambiguous, so the request is
     treated as coming from an unlisted origin (a simple response gets no CORS
     headers and no `vary` header; a preflight is answered `400` with an empty
     body and no allow-origin header).
   - `access-control-request-method`: an `OPTIONS` request that carries the
     header (on any number of lines) is a preflight; if the
     header appears more than once the method is ambiguous and the preflight
     is answered `400` with an empty body and no allow-methods header.
3. Requests with a single, lowercase, well-formed header behave exactly as
   before. The caller's `scope` and its header list are still never mutated.

## Errors

No new error type: the rules above only change which of the already published
outcomes (CORS allowed/unlisted, preflight `204`/`400`, gzip applied/skipped,
`BodyTooLarge`, header injected/skipped) a request gets.

## Regression scope

Published response shaping, CORS response header rules, gzip thresholds and
determinism, `ExceptionMiddleware` conversions, non-HTTP scope passthrough and
all constructor arguments are unchanged.
