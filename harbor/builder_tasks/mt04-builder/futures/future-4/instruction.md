# Future 4 — Bound the gzip output size

`tornado_core` is complete (rounds 1–41): `Response.prepare` validates the
preparation bounds, gzips an eligible payload through `gzip_bytes`, records
`Content-Encoding: gzip` plus a merged `Vary`, and reports the final
`Content-Length`. `max_body` bounds the *input* payload.

Add exactly one capability: bound the *compressed* representation.

## API

```python
Response.prepare(*, method="GET", accept_encoding="", gzip_minimum=256,
                 max_body=1048576, max_gzip_body=None)
```

## Contract

- `max_gzip_body` is the largest compressed representation `prepare` may
  produce. `None` (the default) means unbounded.
- When gzip is applied, the compressed member is measured and compared with
  `max_gzip_body`. A member longer than the limit raises `ValueError`; a member
  exactly at the limit is accepted.
- Only the compressed output size decides the error. A response that is not
  gzipped (below `gzip_minimum`, `identity` selected, an existing
  `Content-Encoding`, or a suppressed body) never consults `max_gzip_body`, so
  a small incompressible payload whose gzip member exceeds the limit is
  rejected even though its input is tiny.
- `max_body` keeps bounding the input payload independently and is checked
  first.
- The error is raised before any header is mutated: a rejected call leaves
  `Content-Encoding`, `Vary`, and `Content-Length` untouched.

## Errors

- `ValueError` when `max_gzip_body` is not `None` and is not a non-negative
  integer (booleans and non-integers are invalid).
- `ValueError` when the compressed member exceeds `max_gzip_body`.
- No other exception type is raised.

## Regression scope

`prepare`'s `gzip_minimum`, `max_body`, `method`, and `accept_encoding`
behavior, `should_gzip`, `gzip_bytes`, `merge_vary`, `is_no_body_status`,
`response_body_allowed`, and all `Headers`/`Response` behavior keep their
canonical results.

## Test

`tests/run.sh` runs from the candidate `app` directory and exercises the
compressed-size boundary (exactly at the limit passes, one byte over fails),
rejection of a tiny incompressible payload, the identity and below-threshold
paths that ignore the limit, independent `max_body` enforcement, limit
validation, no-mutation-on-error, and regression of the canonical gzip
preparation.
