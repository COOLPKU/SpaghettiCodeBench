# Future 2: implicit HEAD support in dispatch

The completed canonical `wsgibound` package in `/app` dispatches by exact path
and normalized method. A `HEAD` request to a route that only declares `GET`
currently answers `405 Method Not Allowed`.

## Delta

Teach `Router.dispatch` to serve `HEAD`. No new public name is added.

## Observable contract

- A `HEAD` request (method matching is already case-insensitive) to a path where
  some route declares `GET` is handled by that route's endpoint, which receives a
  `Request` whose `method` is `"HEAD"`. The response keeps the endpoint's status
  and headers, including a `Content-Length` equal to the byte length of the body
  the response holds, but the emitted body is `[b""]`. `start_response` is
  called once.
- Implicit `HEAD` only applies when no route registered for that same path
  declares `HEAD`. When one does, only routes declaring `HEAD` serve it, and a
  `GET` route for that path never does.
- Every response emitted for a `HEAD` request has the body `[b""]` while keeping
  its status and headers: endpoint responses (including redirects), `404 Not
  Found` and `405 Method Not Allowed` (with its `Allow` header). The
  `Content-Length` is that of the body a non-HEAD request would receive, for
  example `9` for the 404 body.
- The `Allow` header of a 405 response is unchanged: it lists only the declared
  methods, in declaration order, and never adds `HEAD` implicitly.
- Non-`HEAD` requests behave exactly as before.

## Errors

No new exception types. An endpoint that raises or returns something other than
a `Response` behaves as in the published rounds for `HEAD` too: the exception
propagates unchanged, `start_response` is not called and `current_request()`
raises `RuntimeError` afterwards.

## Regression scope

Exact path matching, normalized methods, 404/405 bodies, `Allow` ordering,
request-context handling inside endpoints and cleanup, response emission and
all request/parameter behavior stay unchanged.
