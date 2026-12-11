# Future 3 — Caller-supplied bodyless statuses

`tornado_core` is complete (rounds 1–41): `Response.prepare` validates the
preparation bounds, applies the gzip representation when eligible, records
`Content-Length`, and suppresses the payload for `HEAD` requests and the
built-in bodyless statuses (`1xx`, `204`, `304`) through
`response_body_allowed`.

Add exactly one capability: let the caller declare additional bodyless
statuses.

## API

```python
Response.prepare(*, method="GET", accept_encoding="", gzip_minimum=256,
                 max_body=1048576, no_body_statuses=())
response_body_allowed(status, method="GET", no_body_statuses=())
```

## Contract

- `no_body_statuses` is an iterable of HTTP status codes that must be treated
  as bodyless in addition to the built-in policy.
- A response whose status is in `no_body_statuses` returns `b""` from
  `prepare`, exactly like a built-in bodyless status. `Content-Length` still
  describes the representation: because no gzip representation is attached to
  a suppressed response, it is the byte length of the uncompressed payload.
- `response_body_allowed` reports the combined decision: it is `False` for
  `HEAD`, for the built-in bodyless statuses, and for any status in
  `no_body_statuses`; otherwise it is `True`.
- The default empty iterable reproduces the canonical results.

## Errors

- `ValueError` when an entry of `no_body_statuses` is not an integer HTTP
  status in `100`–`599` (booleans and non-integers are invalid).
- `TypeError` when `no_body_statuses` is a bare string or a non-iterable
  value.
- Validation happens before any header is mutated, so a rejected call leaves
  the response headers untouched.

## Regression scope

`prepare`'s `gzip_minimum`, `max_body`, `method`, and `accept_encoding`
behavior, the built-in `is_no_body_status` classification, `should_gzip`,
`gzip_bytes`, `merge_vary`, and all `Headers`/`Response` behavior keep their
canonical results.

## Test

`tests/run.sh` runs from the candidate `app` directory and exercises a custom
bodyless status returning empty bytes with an unchanged `Content-Length`, the
default policy, `HEAD` interaction, gzip suppression for a custom bodyless
status, `response_body_allowed` directly, status-set validation errors with no
mutation, and regression of the canonical preparation paths.
