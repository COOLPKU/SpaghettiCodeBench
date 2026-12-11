# Future 5 — Request context on ClientError

The canonical app ships the `urlkit` package: immutable `ClientConfig`,
`HttpClient` with `request`/`get`/`post`/`head`, buffered `Response` and typed
`ClientError`, over `urllib.request`. A `ClientError` tells you what went wrong
but not which call produced it: after a redirect the response URL is the final
one, and a transport failure has no response at all. This future adds exactly
one behavior: every failed request reports the request that was made.

## Required behavior

- `ClientError` gains two attributes, `method` and `request_url`, available on
  every instance. They default to `None`.
- Every `ClientError` that `request`, `get`, `post` and `head` raise for a
  failed request sets both, whatever the failure: an unsuccessful HTTP status
  (`raise_for_status=True`, with or without a followed redirect, and the 3xx
  response reported when `follow_redirects=False`) and a transport failure such
  as a refused connection or a `URLError` raised by the transport.
- `method` is the normalized method the client used: the uppercase text sent on
  the wire (`get()` gives `'GET'`, `request('patch', ...)` gives `'PATCH'`).
- `request_url` is the URL the client built for the call: the base URL joined,
  the parameters encoded and merged into any existing query, exactly as it was
  handed to the transport. It is the URL of the original request, not the final
  URL after a followed redirect (that one stays on `error.response.url`).
- A `ClientError` raised by `Response.json()` for a malformed body is not the
  failure of a request: its `method` and `request_url` are `None`, and
  `error.response` is still the response.
- The error's existing contents are unchanged: the typed `ClientError`, its
  `response` (status, headers, content, text) for HTTP failures, `response is
  None` for transport failures, `__cause__`, and the message containing the
  transport reason. A call that succeeds, and `raise_for_status=False`
  returning an error response, raise nothing.

## Errors

No new validation is added. Invalid arguments (`ValueError`/`TypeError`) are
raised before any request exists and are not `ClientError`s.

## Regression scope

Unchanged canonical behavior: request construction, immutable configuration,
header precedence, bodies, timeout precedence, the `Response` views and every
earlier `ClientError` contract.
