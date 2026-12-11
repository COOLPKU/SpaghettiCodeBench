# Future 5 — Strip hop-by-hop header fields

`tornado_core` is complete (rounds 1–41): `Headers.tokens` splits every
physical value of a field into lowercase tokens, `Headers.remove` deletes every
physical line of a name and returns how many it removed, and
`Response.prepare` returns `(status, headers, body)` for identity, gzip,
`HEAD`, bodyless and already-encoded responses, recording `Content-Length`
(and `Content-Encoding` plus `Vary` when it gzips).

Add exactly one capability: remove connection-scoped (hop-by-hop) fields from
a header collection, and let `prepare` apply that to the response it prepares.

## API

```python
Headers.strip_hop_by_hop() -> int
Response.prepare(*, method="GET", accept_encoding="", gzip_minimum=256,
                 max_body=1048576, strip_hop_by_hop=False)
```

## Contract

- `Headers.strip_hop_by_hop()` removes every physical line, in any spelling,
  of each of these names: `Connection`, `Keep-Alive`, `Proxy-Authenticate`,
  `Proxy-Authorization`, `TE`, `Trailer`, `Transfer-Encoding`, `Upgrade`, and
  of every name listed as a token of any `Connection` line (all `Connection`
  lines count, tokens as `Headers.tokens` returns them, so repeated and
  comma-separated values are covered). Tokens that are not valid field names
  are ignored.
- The representation fields `Content-Length`, `Content-Encoding`,
  `Content-Type` and `Vary` are never removed, even when a `Connection` token
  names them.
- The method returns the number of physical lines removed (`0` when nothing
  matched, so a second call returns `0`). Every other field keeps its spelling,
  value and relative order.
- `prepare(strip_hop_by_hop=True)` applies the same removal to the response
  headers before it records anything else, on every path: identity, gzip,
  `HEAD`, bodyless statuses, and an existing `Content-Encoding`. The other
  published behavior (body, compression, `Content-Length`, `Vary`) is unchanged.
  The default `False` leaves the headers as before.
- `prepare` leaves the headers unchanged when it raises: the published bound
  checks (`gzip_minimum`, `max_body`) and the new flag validation all happen
  before anything is removed.

## Errors

`TypeError` when `strip_hop_by_hop` is not a `bool` (`1`, `"yes"` and `None`
are invalid). `ValueError` for the published bound errors, unchanged. No
exception for tokens that are not valid names.

## Regression scope

`tokens`, `remove`, `get`, `get_all`, `items`, `__contains__`, `len`, `copy`,
`set`, `set_all`, `Response.set_header`/`add_header`/`remove_header`, the gzip
helpers, `Vary` merging and the other `prepare` behavior keep their canonical
results.

## Test

`tests/run.sh` runs from the candidate `app` directory and covers the fixed
name set, `Connection`-listed names across repeated and mixed-case lines, the
protected representation fields, junk tokens, return counts and idempotence,
order preservation, `prepare` on its identity, gzip, `HEAD`, `204` and
already-encoded paths, the default (`False`) behavior, and validation errors
that must leave the headers untouched.
