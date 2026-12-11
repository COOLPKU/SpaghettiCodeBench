# Round 8: Redirect helper

Add Response.redirect(location, status=302) producing an empty body, the Location header and Content-Length "0". Status 302 renders "302 Found" and a custom status keeps the Location header.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response.redirect("/login") has status 302 and an empty body
- as_wsgi reports "302 Found" and Content-Length "0"

Errors and side effects:
The default content type stays text/plain; no automatic HTML body is generated.
