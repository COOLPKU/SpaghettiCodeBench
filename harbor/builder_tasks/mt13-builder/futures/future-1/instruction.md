# Future 1: header injection safety

The completed canonical `wsgibound` package in `/app` already builds responses
through several paths: the `Response` constructor (`headers=`, `content_type=`),
`set_header`, `add_header`, `Response.redirect` and `Response.json`. None of
them checks what it stores, so a CR/LF in a value can inject a header line.

## Delta

Make every one of those paths reject unsafe header fields with the same rule.
No new public name is added.

## Observable contract

A header **name** is unsafe when it is empty or contains `:`, `\r`, `\n` or a
NUL character (`\x00`). A header **value** is unsafe when it contains `\r`, `\n`
or NUL. Every other value is accepted unchanged, including the empty string,
tabs, spaces, `:` and `;` (for example `"a: b; c=d"`).

The rule applies to each of these entry points:

- `Response(body, headers=[...])`: every supplied pair;
- `Response(body, content_type=...)`: the content-type value;
- `Response.set_header(name, value)` and `Response.add_header(name, value)`;
- `Response.redirect(location, status=302)`: the `location` value;
- `Response.json(data, status=200, headers=[...])`: every supplied pair.

## Errors

An unsafe field raises `ValueError`. Rejection is atomic: after a rejected
`set_header` the response is exactly as before (in particular every existing
occurrence of that header is still present, in order, and nothing was
removed), and a rejected `add_header` adds nothing. A constructor or helper that
raises produces no response object.

An endpoint that raises this `ValueError` inside `Router.dispatch` propagates it
unchanged, never calls `start_response`, and leaves no request context behind
(`current_request()` raises `RuntimeError` afterwards).

## Regression scope

Header replacement across case, repeated fields, default `Content-Type`,
`Content-Length` emission, redirect `Location`, JSON bodies and the router
behavior from the published rounds stay unchanged for safe input.
