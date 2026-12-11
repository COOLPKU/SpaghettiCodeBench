# Future 2 — Default query parameters in ClientConfig

The canonical app ships the `urlkit` package: immutable `ClientConfig`,
`HttpClient` with `request`/`get`/`post`/`head`, buffered `Response` and typed
`ClientError`, over `urllib.request`. Query parameters are currently supplied
per call only. This future adds exactly one behavior: query parameters
configured once on the client that join every request.

## Required behavior

- `ClientConfig` gains `default_params` (keyword, default `None`; `None` and an
  empty mapping mean no defaults). It is a mapping from parameter name to
  value, with the same value rules as the per-call `params` of `request`: a
  `None` value is skipped, a list or tuple sends one pair per item in order,
  blank values are kept, anything else is sent as its text.
- Every request issued through `request`, `get`, `post` and `head` sends the
  configured defaults in the query string in addition to the call's own
  `params` and to any query already present in the URL, after base-URL joining.
  The defaults apply even when the call passes no `params`.
- A configured default for a key is sent only when neither the URL's own query
  string nor the call's `params` mention that key. A call `params` key whose
  value is `None` still counts as mentioning it: it suppresses the default and
  sends nothing for that key. All other earlier query rules are unchanged (the
  URL's own query is preserved, `None` call values are skipped, reserved
  characters are percent-encoded, a list sends repeated pairs).
- The relative order of the pairs is not part of the contract.
- The default parameters are snapshotted when the config is built: changing the
  mapping you passed (or a list value inside it) afterwards changes nothing,
  and the configuration stays immutable. A call never changes the config, the
  caller's `params` mapping, or any later request.
- When there are no defaults the request URL is exactly what it was before,
  including no trailing `?` when there are no parameters at all.
- `response.url` reports the URL that was transmitted, defaults included.

## Errors

`ClientConfig(default_params=<non-mapping>)` raises `TypeError` at
construction time; a string, a list of pairs and an integer are all rejected.
A non-mapping per-call `params` still raises `TypeError` before anything is
sent, with or without defaults configured.

## Regression scope

Unchanged canonical behavior: base-URL joining, per-call and existing-URL query
encoding, header and body handling, HEAD without a body, timeout precedence,
`Response` views, `raise_for_status`/`follow_redirects` behavior and every
`ClientError` contract.
