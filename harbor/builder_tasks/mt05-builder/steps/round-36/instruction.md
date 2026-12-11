# Round 36: Control inherited query keys

request_query_allowlist on url_for limits inherited request query keys only. When the allowlist is supplied, inherited pairs are filtered first and an explicit `query` mapping is then merged after them (explicit keys win on collision); without an allowlist, R28's replacement rule applies unchanged. Router defaults continue through their own rules.
