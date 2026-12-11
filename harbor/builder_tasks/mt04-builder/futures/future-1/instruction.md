# Future 1 — Bound the number of header fields

`tornado_core` is complete (rounds 1–41): `Headers` stores physical
`(name, value)` field lines in wire order and is built from `lines`, `add`,
`set`, `set_all`, `copy`, `remove` and `clear`; `Response` exposes
`set_header`, `add_header`, `set_content_type` and `prepare`, and `prepare`
records `Content-Length` (plus `Content-Encoding` and `Vary` when it gzips)
on the response headers.

Add exactly one capability: an optional cap on how many physical header lines
a collection may hold.

## API

```python
Headers(lines=(), *, max_fields=None)
```

`max_fields` is the largest number of physical field lines (`len(headers)`)
the collection may ever hold. `None` (the default) means unbounded and
reproduces the canonical behavior.

## Contract

- A mutation whose resulting `len(headers)` would exceed `max_fields` raises
  `ValueError` and leaves the collection exactly as it was (same fields, same
  order). A result exactly at the limit is accepted.
- The limit applies to every way fields are added: the constructor's `lines`,
  `add`, `set`, `set_all`, and therefore `Response.set_header`,
  `Response.add_header` and `Response.set_content_type`.
- The resulting length is what counts, not the number of values supplied:
  `set` of a name that already has lines replaces them, and `set_all` replaces
  every same-name line, so either may be accepted on a full collection when
  the replacement is not longer than what it replaces. `set_all(name, [])`
  never fails.
- `remove` and `clear` free capacity again.
- `copy()` returns an independent collection that keeps the same limit.
- A `Response` built with `headers=h` keeps working on `h`, so its header
  helpers and `prepare` run under `h`'s limit.
- `Response.prepare` records `Content-Length` and, when it gzips, also
  `Content-Encoding` and `Vary`, through the response's own headers. If
  recording them would push the headers past their limit, `prepare` raises
  `ValueError` and the response headers are unchanged (no field of the failed
  call is left behind). Fields that already exist are replaced, not added.
- Existing validation is unchanged: an invalid line, name or value still
  raises `ValueError` and leaves the collection untouched.

## Errors

`ValueError` when `max_fields` is neither `None` nor a non-negative integer
(booleans and non-integers are invalid), and `ValueError` when a mutation
would exceed the limit. No other exception type is raised for these cases.

## Regression scope

Lookup (`get`, `get_all`, `tokens`, `items`, `__contains__`, `len`), the
position rules of `set` and `set_all`, `Response.set_content_type`
injection rejection, `Response.prepare` (identity, gzip, `HEAD`, bodyless
statuses, existing `Content-Encoding`, its bound errors) and the Accept-Encoding
helpers keep their canonical results when no limit is configured.

## Test

`tests/run.sh` runs from the candidate `app` directory and covers the
constructor, `add`, `set`, `set_all`, `copy`, `remove`/`clear`, the three
`Response` header helpers and `prepare` on a limited collection, always
checking that a rejected call leaves the headers unchanged and that calls that
fit the limit still behave exactly as before.
