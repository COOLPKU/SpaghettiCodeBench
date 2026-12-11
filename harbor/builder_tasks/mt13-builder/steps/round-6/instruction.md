# Round 6: Repeated response headers

Add Response.add_header(name, value) appending duplicate fields. Headers.getlist keeps declaration order including duplicates and WSGI emission preserves all occurrences, for example two Set-Cookie fields.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Two add_header calls yield getlist == ["a=1", "b=2"]
- as_wsgi headers contain both Set-Cookie values in order

Errors and side effects:
No merging or deduplication occurs.
