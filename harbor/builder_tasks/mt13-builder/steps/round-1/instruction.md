# Round 1: Bytes response object

Add Response(body=b"", status=200, headers=None, content_type=None) storing a bytes body and an integer status. Response(b"hello") exposes body == b"hello" and status == 200; a custom status is preserved. No WSGI emission is required yet.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response(b"hello").body == b"hello"
- Response(b"x", status=201).status == 201

Errors and side effects:
No side effects; the body is stored unchanged and headers are kept as supplied pairs.
