# Round 2: Return 404 for an unmatched path

When no route matches an HTTP path, Router must emit status 404 with a plain text Not Found body and must not call any endpoint.
