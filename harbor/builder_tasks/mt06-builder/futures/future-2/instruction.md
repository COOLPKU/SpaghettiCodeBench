# Future 2 — fail-fast validation of configured header names and values

The canonical app ships the stdlib-only ASGI middleware slice in
`edgeflow/__init__.py`: `HeadersMiddleware`, `CORSMiddleware`,
`GZipMiddleware`, `BodyLimitMiddleware`/`BodyTooLarge` and
`ExceptionMiddleware`. Header names and values that a caller configures are
currently accepted blindly: an empty or malformed name is only noticed (and the
header silently dropped) when a response goes out, and a value containing line
breaks is emitted as is. This change adds exactly one capability: every
configured header name and value is validated when the middleware is
constructed.

## Required behavior

A configured header **name** is valid when, after lowercasing and latin-1
encoding, it is non-empty and every byte is in the visible ASCII range 33-126
(the same rule round 8 applies to response headers: `tick:ok` is valid, the
empty name and `bad name` are not). A configured header **value** is valid
when its latin-1 encoding contains none of the bytes `\r`, `\n` or `\0`
(leading/trailing whitespace, tabs, empty values and the like stay valid).

The rules apply to every entry of every option below, not only the first one:

| class | option | what is checked |
|---|---|---|
| `HeadersMiddleware` | `additions` | name and value of each pair |
| `HeadersMiddleware` | `replacements` | name and value of each pair |
| `HeadersMiddleware` | `append` | name and value of each pair |
| `HeadersMiddleware` | `request_additions` | name and value of each pair |
| `HeadersMiddleware` | `removals` | each name |
| `CORSMiddleware` | `headers` | each name; an entry must also not contain `,` |
| `CORSMiddleware` | `methods` | each method, which must follow the name rule (checked after uppercasing) and must not contain `,` |

## Errors

An invalid entry makes the constructor raise `ValueError` before any request is
processed. Valid configurations behave exactly as before: matching is still
case-insensitive, values are still trimmed when a response is sent, and the
inputs the caller passed in (lists, tuples) are not modified.

## Regression scope

Response shaping order, the round 8 dropping of invalid names from responses
that the application itself produces, CORS allowlist and preflight rules,
`request_additions` rules and non-HTTP passthrough, together with the
`GZipMiddleware`, `BodyLimitMiddleware` and `ExceptionMiddleware` constructors,
are unchanged.
