# Future 1 — Injectable opener in ClientConfig

The canonical app ships the `urlkit` package: immutable `ClientConfig`,
`HttpClient` with `request`/`get`/`post`/`head`, buffered `Response` and typed
`ClientError`, over `urllib.request`. This future adds exactly one behavior: a
caller-provided opener callable that replaces the module-level transport.

## Required behavior

- `ClientConfig` gains `opener: object = None` as its last field, so the
  existing keyword and positional construction keeps working.
- With `opener is None` (the default) requests use the canonical transports:
  `urlopen(...)`, or `build_opener(_NoRedirect).open(...)` when
  `follow_redirects=False`. Monkeypatching `urlkit.urlopen` must keep working.
- With `opener` set to a callable, every request calls
  `opener(request, timeout=effective_timeout)` with the same prepared
  `urllib.request.Request` the built-in transport would receive, and treats the
  returned object as the opened transport: `status`, `headers.items()`,
  `read()`, `geturl()` and use as a context manager, exactly as on the
  canonical path.
- `effective_timeout` keeps the canonical rule: the per-call `timeout` wins,
  otherwise `config.timeout`, otherwise `None`. It is passed to the opener as
  the `timeout` keyword even when it is `None`.
- The injected opener takes precedence over the redirect policy: when an
  opener is set it is the only transport used, regardless of
  `follow_redirects`.
- Request construction and failure mapping are unchanged: base-URL joining,
  parameter encoding, default and per-request headers, `Accept` default, JSON
  and text bodies, the HEAD body rule, `HTTPError` to `ClientError` with
  `error.response`, and `raise_for_status=False` returning the response.

## Errors

`ClientConfig(opener=<non-callable>)` raises `TypeError` whose message mentions
`opener`, at construction time. `opener=None` and any callable are accepted.
A `URLError` raised by the opener becomes `ClientError(reason, url=target)`
with `response is None` and `__cause__` set to the original error; an
`HTTPError` raised by the opener keeps the canonical status handling.

## Regression scope

Unchanged canonical behavior: immutable configuration, base-URL joining,
reserved-character and repeated-value query encoding, default/per-request
header precedence, `Content-Type` for JSON bodies, HEAD without a body,
`Response` views (`status_code`, `headers`, `content`, `text`, `url`,
`closed`, `json()`), and every `ClientError` contract.
