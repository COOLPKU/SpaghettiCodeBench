# Round 5: Case-insensitive response headers

Add Response.headers returning a case-insensitive Headers view and Response.set_header(name, value) replacing every existing occurrence regardless of case. headers[name] raises KeyError when absent; get(name, default) returns the default.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response(b"", headers=[("X-Test", "one")]).headers["x-test"] == "one"
- set_header replaces rather than duplicates

Errors and side effects:
Items preserve the supplied name spelling; only lookup normalizes case.
