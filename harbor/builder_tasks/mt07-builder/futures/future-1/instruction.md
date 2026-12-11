# Future 1 — writer record size limit

The canonical app ships the `fluxslice` package: the schema-aware query
containers, the editable `Point` with line-protocol serialization, and the
synchronous/batching `WriteApi` with its `HttpTransport`. Every record accepted
by `WriteApi.write` (a `Point`, a `str`, or a bytes-like object) and by
`WriteApi.write_points` is normalized to one newline-terminated payload before it
is sent or queued. This change adds exactly one capability: an optional size
limit that every one of those paths must enforce.

## Required behavior

Extend the constructor to `WriteApi(transport, batch_size=1, *, max_line_bytes=None)`.

- `max_line_bytes=None` (the default) means no limit; canonical41 behavior is
  unchanged.
- Otherwise `max_line_bytes` is a positive `int` (`bool` is rejected). The *size*
  of a record is the number of UTF-8 bytes of its normalized payload **without**
  the trailing newline. A record larger than `max_line_bytes` is rejected; a
  record whose size equals the limit is accepted. A record that normalizes to
  nothing (a `Point` without fields, an empty string) is still ignored as in
  canonical41 and is never too large.
- `write(record)` applies the limit to the normalized payload of that call, for
  `Point`, `str`, `bytes`, `bytearray` and `memoryview` records alike, in
  synchronous and in batching mode.
- `write_points(points)` applies the limit to **each point's own line**, not to
  the combined payload: points that individually fit are accepted together even
  when their combined size is larger than `max_line_bytes`.
- A rejected record has no effect. Nothing is sent, nothing is queued, and
  records already queued by a batching writer stay queued unchanged. For
  `write_points`, one oversized point rejects the whole call, so none of its
  points is sent or queued.
- Accepted records are delivered exactly as before: same bytes, same order, same
  batching threshold, `flush`, `close` and loopback behavior.

## Errors

- `ValueError` from the constructor, before any transport I/O, when
  `max_line_bytes` is neither `None` nor a positive `int` (zero, negatives,
  `bool`, `float`, `str` are rejected).
- `ValueError` when a record is larger than `max_line_bytes`, as described above.
- Check order stays: a closed writer raises `RuntimeError` first, an unsupported
  record type (or a non-`Point` anywhere in `write_points`) raises `TypeError`
  next, and only then is the size checked.

## Regression scope

`Point` serialization, `write` for `Point`/`str`/bytes-like records, `batch_size`
validation and threshold batching, `flush`, `close` and the closed-writer
`RuntimeError`, failure-preserving retries after a `TransportError`,
`write_points`, and `HttpTransport` over a real loopback server remain exactly as
in canonical41 and must keep passing.
