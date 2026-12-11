# Round 13: Configure slash redirects

Router(redirect_slashes=True) must redirect a path missing or adding one trailing slash when the alternate path matches; emit 307 and Location for the alternate path, preserving query_string. `redirect_slashes` defaults to True when omitted.
