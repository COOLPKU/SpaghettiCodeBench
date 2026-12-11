# Round 3: String body encoding

Normalize str bodies to UTF-8 bytes in the constructor: Response("h\u00e9llo").body equals b"h\xc3\xa9llo" and Content-Length counts encoded bytes, not characters.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response("h\u00e9llo").body == b"h\xc3\xa9llo"
- as_wsgi reports Content-Length "6"

Errors and side effects:
Encoding is deterministic; no locale dependency.
