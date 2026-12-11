# Future 4 — Response body size limit

The canonical app ships the `urlkit` package: immutable `ClientConfig`,
`HttpClient` with `request`/`get`/`post`/`head`, buffered `Response` and typed
`ClientError`, over `urllib.request`. Every response body is buffered in memory
without a bound. This future adds exactly one behavior: a configurable upper
bound on the buffered body that holds on every response path.

## Required behavior

- `ClientConfig` gains `max_response_bytes` (keyword, default `None`). `None`
  keeps today's behavior: no limit.
- With an integer limit `n`, a response whose body is longer than `n` bytes is
  never returned: the request raises `ClientError` and `error.response is
  None`. A body of exactly `n` bytes is accepted and returned unchanged. `n == 0`
  accepts only empty bodies.
- The limit is checked on every response path of `request`, `get`, `post` and
  `head`: a successful response, an HTTP error response (the oversized
  failure replaces the usual status error, whether `raise_for_status` is `True`
  or `False`, so `raise_for_status=False` never hands back an oversized
  response), and the final response of a followed redirect. When
  `follow_redirects=False` the redirect response's own body is what is limited.
  A `HEAD` response has no body and is never over the limit.
- An HTTP error response within the limit behaves exactly as before: with
  `raise_for_status=True` a `ClientError` whose `response` carries the status,
  headers and body; with `False` the response is returned.
- The transport is still closed when the limit is exceeded, and the client is
  unaffected for later requests. Defaults of the configuration (immutability,
  header snapshot, other fields) are unchanged.

## Errors

`max_response_bytes` must be a real `int` or `None`: `ClientConfig` raises
`TypeError` for `True`, `False`, floats, strings and lists, and `ValueError`
for a negative integer, at construction time.

## Regression scope

Unchanged canonical behavior: base-URL joining, query encoding, headers and
bodies, HEAD without a body, timeout precedence, the `Response` views
(`status_code`, `headers`, `content`, `text`, `url`, `closed`, `json()`) and
every other `ClientError` contract.
