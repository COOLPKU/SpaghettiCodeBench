# Round 13: Request header access

Add Request.headers collecting HTTP_* plus CONTENT_TYPE and CONTENT_LENGTH into a case-insensitive Headers view. get returns the raw field value, getlist splits comma-separated values and strips whitespace, and lookups ignore name case.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- HTTP_X_TRACE gives headers["X-Trace"] == "abc"
- Accept splits into two trimmed values

Errors and side effects:
Only HTTP_*, CONTENT_TYPE and CONTENT_LENGTH become headers; other environ keys are ignored.
