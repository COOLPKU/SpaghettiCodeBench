# Round 15: URL-encoded form bodies

Add urlencoded form parsing as Request.form and BadRequest (status 400). Only "application/x-www-form-urlencoded" (parameters allowed) is parsed with the query decoding rules; other content types yield an empty MultiValues. Read CONTENT_LENGTH bytes; a stream shorter than the declared length raises BadRequest.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "a=1&a=2&b=x+y" yields getlist("a") == ["1", "2"]
- a text/plain body yields an empty form

Errors and side effects:
The body is read once through wsgi.input; a short stream raises BadRequest instead of returning partial data.
