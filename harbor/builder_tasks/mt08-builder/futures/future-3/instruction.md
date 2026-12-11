# Future 3 — Case-insensitive header names on the request path

The canonical app ships the `urlkit` package: immutable `ClientConfig`,
`HttpClient` with `request`/`get`/`post`/`head`, buffered `Response` and typed
`ClientError`, over `urllib.request`. Header names are case-insensitive in HTTP,
but the client currently combines and defaults request headers by exact
spelling: a configured `content-type` does not stop the JSON default from being
added, and `{'x-id': ...}` in the config next to `{'X-ID': ...}` on a call is
two different entries. This future adds exactly one behavior: one
case-insensitive rule for request header names everywhere headers are combined
or defaulted.

## Required behavior

- Applies to every request issued through `request`, `get`, `post` and `head`,
  for headers set in `ClientConfig(headers=...)` and in the call's `headers`.
- A per-request header replaces the configured header of the same name
  regardless of case. Exactly one header of that name reaches the server (name
  compared case-insensitively) and it carries the per-request value. Headers
  with different names are all kept. Which spelling of the name is used on the
  wire is not part of the contract.
- The default `Accept: application/json` is added only when neither the config
  nor the call supplies an `Accept` header in any spelling. A supplied `Accept`
  is the only `Accept` sent, with its own value.
- The `Content-Type: application/json` that accompanies `json_body` is added
  only when neither the config nor the call supplies a `Content-Type` in any
  spelling; otherwise the supplied value is the only `Content-Type` sent and the
  body is still the JSON encoding. A supplied `Content-Type` is also the only
  `Content-Type` sent for a `data` body.
- A `User-Agent` supplied through the config or the call, in any spelling, is
  the only `User-Agent` that reaches the server.
- With no conflicting supplied header the canonical behavior is unchanged (the
  `Accept` and JSON `Content-Type` defaults, per-request override of the same
  spelling, the caller's mappings never mutated, `config.headers` an isolated
  read-only snapshot that keeps the spelling it was given).

## Errors

Two names that differ only by case inside the same mapping are ambiguous:
`ClientConfig(headers=...)` raises `ValueError` at construction, and a call
`headers` mapping raises `ValueError` before anything is sent. The same name in
the config and in the call is not ambiguous (the call overrides). A call
`headers` value that is not a mapping still raises `TypeError`.

## Regression scope

Unchanged canonical behavior: base-URL joining, query encoding, bodies, HEAD
without a body, timeout precedence, `raise_for_status`/`follow_redirects`
behavior, `Response` views and every `ClientError` contract.
