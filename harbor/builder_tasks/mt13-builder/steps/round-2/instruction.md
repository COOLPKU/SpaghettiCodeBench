# Round 2: WSGI response emission

Add Response.as_wsgi(start_response): build the status string from the response status, pass a header list to start_response, and return a one-item list containing the body. The status line is "200 OK" for 200; headers default Content-Type to "text/plain; charset=utf-8" and always append Content-Length with the body byte length.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response(b"hello").as_wsgi(capture) returns [b"hello"]
- capture receives status "200 OK" and Content-Length "5"

Errors and side effects:
start_response is called once; the returned iterable has exactly one bytes chunk.
