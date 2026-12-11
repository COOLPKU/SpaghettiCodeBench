# Round 28: Inherit request query by default

When request_scope is supplied and query is omitted, url_for inherits its raw query_string; an explicit query replaces inherited pairs.
