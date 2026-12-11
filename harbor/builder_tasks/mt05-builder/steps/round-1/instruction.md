# Round 1: Dispatch one static HTTP route

Implement the public router API in the root-level `router.py` module. Add `Router(routes)` and `Route(path, endpoint)` for one exact GET path; for a matching HTTP scope, Router must invoke the endpoint with scope, receive, and send. The evaluator-owned response adapter captures the endpoint's minimal ASGI response; Router need not construct response messages in R1.
