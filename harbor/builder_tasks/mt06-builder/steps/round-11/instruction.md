# Round 11: Allow simple CORS origin

Add `CORSMiddleware(app, origins=(), methods=('GET',), headers=(), credentials=False, max_age=600)`. For an HTTP request whose `origin` header is listed in `origins`, the response start gains `access-control-allow-origin` with that exact origin; all other response headers are preserved. Requests without a listed origin get no CORS header.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Origin `http://ok.example` in `origins` adds `(b'access-control-allow-origin', b'http://ok.example')`.
- Origin `http://bad.example` gets no `access-control-allow-origin` header.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
