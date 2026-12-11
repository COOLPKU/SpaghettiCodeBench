# Round 40: Bounded WSGI dispatch

Add Router with add(path, endpoint, methods=("GET",)) and dispatch(environ, start_response): match request.path exactly, then a normalized method; invoke endpoint(request), require a Response, and emit it. Unmatched paths return 404 "Not Found"; matched paths with no matching method return 405 "Method Not Allowed" with an Allow header listing declared methods in order.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Router().add("/hello", endpoint) then dispatch({"PATH_INFO": "/hello"}, start_response) returns the endpoint body
- dispatch({"PATH_INFO": "/missing"}, start_response) returns [b"Not Found"] with status 404

Errors and side effects:
Endpoints must return Response; a wrong return type raises TypeError before start_response is called.
