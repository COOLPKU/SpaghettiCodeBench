# Future 2 — A second compression coding for `prepare`

`tornado_core` is complete (rounds 1–41): `parse_accept_encoding`,
`encoding_quality` (wildcard and `identity` default) and `choose_encoding`
negotiate a coding, and `Response.prepare` gzips an eligible payload, then
records `Content-Encoding`, a merged `Vary` and `Content-Length`. It skips
payloads that are below `gzip_minimum`, suppressed (`HEAD`, bodyless statuses)
or already encoded.

Add exactly one capability: `deflate` as a second coding that `prepare` can
apply, with the caller choosing which codings are allowed.

## API

```python
deflate_bytes(body) -> bytes
Response.prepare(*, method="GET", accept_encoding="", gzip_minimum=256,
                 max_body=1048576, codings=("gzip",))
```

## Contract

- `deflate_bytes(body)` returns the zlib-wrapped DEFLATE stream (the format
  HTTP calls `deflate`) of a bytes payload: deterministic, valid for an empty
  payload, and it round-trips through `zlib.decompress`.
- `codings` is the ordered sequence of compression codings `prepare` may apply;
  each entry is exactly `"gzip"` or `"deflate"`. The default `("gzip",)`
  reproduces the canonical behavior.
- The coding is negotiated over the candidates `tuple(codings) + ("identity",)`,
  each scored by the published quality rules (`parse_accept_encoding` and
  `encoding_quality`: an explicit entry, else `*`, with `identity` defaulting to
  `1.0` when the value never mentions it). The highest positive quality wins
  and, on a tie, the earlier candidate wins (so a compression coding beats
  `identity` on a tie, and `codings` order decides between the two codings).
  No new parameter is added to `choose_encoding`, which keeps its published
  form.
  Compression is applied only when the winner is one of `codings`; when it is
  `identity` or nothing is acceptable the payload stays uncompressed, exactly
  like the canonical identity path. An empty `codings` never compresses.
- When a coding is applied `prepare` uses `gzip_bytes` or `deflate_bytes`,
  sets `Content-Encoding` to the coding name, merges `Accept-Encoding` into
  `Vary`, and records `Content-Length` of the compressed bytes.
- Every existing condition still decides first whether compression is
  attempted at all: the payload must reach `gzip_minimum` (inclusive), the
  method and status must allow a body, and the response must not already
  declare a `Content-Encoding` (it is preserved and the payload untouched).
  A suppressed response still returns `b""`.
- `prepare`'s published bound checks (`gzip_minimum`, `max_body`) still raise
  `ValueError` before anything is changed.

## Errors

- `TypeError` when `codings` is a string, bytes, or not iterable.
- `ValueError` when an entry of `codings` is not exactly `"gzip"` or
  `"deflate"` (case-sensitive, any other type included), or when an entry
  repeats.
- Validation happens before any header is changed, so a rejected call leaves
  the response headers untouched.

## Regression scope

`should_gzip`, `accepts_gzip`, `accepted_encodings`, `choose_encoding` (tie
order), `gzip_bytes`, `merge_vary`, `is_no_body_status`,
`response_body_allowed` and all `Headers`/`Response` behavior keep their
canonical results.

## Test

`tests/run.sh` runs from the candidate `app` directory and drives `prepare`
through a table of `Accept-Encoding` values and `codings` orders (ties,
q-values, wildcard, refused coding, gzip accepted but not allowed, empty
`codings`), the `gzip_minimum` boundary, `HEAD`/`204`, an existing
`Content-Encoding`, the bound errors, and `codings` validation errors with no
header mutation, plus `deflate_bytes` round trips.
