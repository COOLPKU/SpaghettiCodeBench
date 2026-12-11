# Round 7: Status text for known and unknown codes

Add status_text(status) used by as_wsgi: codes 200, 201, 204, 301, 302, 304, 400, 404, 405, 413 and 500 map to reason phrases; any other code uses "Unknown" so 599 renders "599 Unknown".

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- status 201 renders "201 Created"
- status 599 renders "599 Unknown"

Errors and side effects:
The numeric status is always preserved before the phrase.
