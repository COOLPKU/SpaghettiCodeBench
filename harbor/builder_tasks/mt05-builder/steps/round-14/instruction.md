# Round 14: Disable slash redirects

Router(redirect_slashes=False) must not redirect alternate slash paths; unmatched variants return 404 while canonical paths still dispatch.
