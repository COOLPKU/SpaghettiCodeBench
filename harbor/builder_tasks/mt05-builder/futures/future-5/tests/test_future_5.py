"""Future 5: Router.dispatch_decision(method, path) reports the dispatch decision without serving a request."""

import asyncio

import pytest

from router import Route, Router


def request(router, path="/", method="GET"):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": method, "scheme": "http", "path": path,
             "raw_path": path.encode(), "query_string": b"", "headers": [],
             "server": ("test.local", 80)}
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    asyncio.run(router(scope, receive, send))
    starts = [m for m in messages if m["type"] == "http.response.start"]
    assert starts, "router sent no http.response.start"
    return {"status": starts[-1]["status"],
            "headers": {k.decode().lower(): v.decode() for k, v in starts[-1]["headers"]}}


def tagged(tag, calls):
    async def app(scope, receive, send):
        calls.append((tag, scope["method"], dict(scope.get("path_params") or {})))
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": tag.encode()})
    return app


def build(calls, **options):
    routes = [
        Route("/", tagged("home", calls), name="home"),                                          # 0
        Route("/users/", tagged("users", calls), name="users"),                                  # 1
        Route("/users/{user_id}", tagged("user", calls), name="user"),                           # 2
        Route("/users/{user_id}", tagged("user-del", calls), methods=["DELETE"]),                # 3
        Route("/items/{item_id:int}", tagged("item", calls), name="item"),                       # 4
        Route("/items/{item_id:int}", tagged("item-post", calls), methods=["post"]),             # 5
        Route("/docs/", tagged("docs", calls), name="docs"),                                     # 6
        Route("/files/{fname}/", tagged("file", calls), methods=["PUT"], name="file"),           # 7
    ]
    return Router(routes, **options), routes


TAGS = {0: "home", 1: "users", 2: "user", 3: "user-del", 4: "item", 5: "item-post", 6: "docs", 7: "file"}

# (method, path, kind, detail)
#   match: detail = (route index, path_params); options/method_not_allowed: allow list;
#   redirect: location; not_found: None
ROWS = [
    ("GET", "/", "match", (0, {})),
    ("HEAD", "/", "match", (0, {})),
    ("get", "/", "match", (0, {})),
    ("OPTIONS", "/", "options", ["GET", "HEAD"]),
    ("POST", "/", "method_not_allowed", ["GET", "HEAD"]),
    ("GET", "/users/", "match", (1, {})),
    ("GET", "/users", "redirect", "/users/"),
    ("GET", "/users/ann", "match", (2, {"user_id": "ann"})),
    ("DELETE", "/users/ann", "match", (3, {"user_id": "ann"})),
    ("delete", "/users/ann", "match", (3, {"user_id": "ann"})),
    ("PUT", "/users/ann", "method_not_allowed", ["DELETE", "GET", "HEAD"]),
    ("OPTIONS", "/users/ann", "options", ["DELETE", "GET", "HEAD"]),
    ("GET", "/users/ann/", "redirect", "/users/ann"),
    ("GET", "/users/ann/extra", "not_found", None),
    ("GET", "/items/12", "match", (4, {"item_id": 12})),
    ("POST", "/items/12", "match", (5, {"item_id": 12})),
    ("PATCH", "/items/12", "method_not_allowed", ["GET", "HEAD", "POST"]),
    ("OPTIONS", "/items/12", "options", ["GET", "HEAD", "POST"]),
    ("GET", "/items/x", "not_found", None),
    ("GET", "/docs/", "match", (6, {})),
    ("GET", "/docs", "redirect", "/docs/"),
    ("HEAD", "/docs", "redirect", "/docs/"),
    ("PUT", "/files/a", "redirect", "/files/a/"),
    ("PUT", "/files/a/", "match", (7, {"fname": "a"})),
    ("GET", "/files/a/", "method_not_allowed", ["PUT"]),
    ("OPTIONS", "/files/a/", "options", ["PUT"]),
    ("GET", "/nope", "not_found", None),
    ("OPTIONS", "/nope", "not_found", None),
]

# The public slash-redirect policy does not specify the method-miss case.
# Check these against actual dispatch rather than assuming which rule it uses.
ALTERNATE_METHOD_MISSES = [("POST", "/docs"), ("OPTIONS", "/docs"), ("GET", "/files/a")]

STATUS = {"match": 200, "options": 204, "method_not_allowed": 405, "redirect": 307, "not_found": 404}


def expected_for(kind, detail, redirect_slashes):
    if kind == "redirect" and not redirect_slashes:
        return "not_found", None
    return kind, detail


@pytest.mark.parametrize("redirect_slashes", [True, False])
def test_decision_reports_every_dispatch_outcome(redirect_slashes):
    calls = []
    router, routes = build(calls, redirect_slashes=redirect_slashes)
    for method, path, kind, detail in ROWS:
        kind, detail = expected_for(kind, detail, redirect_slashes)
        result = router.dispatch_decision(method, path)
        label = (method, path)
        assert result["kind"] == kind, label
        if kind == "match":
            index, params = detail
            assert set(result) == {"kind", "route", "path_params"}, label
            assert result["route"] is routes[index], label
            assert result["path_params"] == params, label
        elif kind in ("options", "method_not_allowed"):
            assert set(result) == {"kind", "allow"}, label
            assert result["allow"] == detail, label
        elif kind == "redirect":
            assert set(result) == {"kind", "location"}, label
            assert result["location"] == detail, label
        else:
            assert set(result) == {"kind"}, label
    assert calls == [], "dispatch_decision must not call any endpoint"


@pytest.mark.parametrize("redirect_slashes", [True, False])
def test_decision_agrees_with_actual_dispatch(redirect_slashes):
    calls = []
    router, routes = build(calls, redirect_slashes=redirect_slashes)
    paths = [(method, path) for method, path, _, _ in ROWS] + ALTERNATE_METHOD_MISSES
    for method, path in paths:
        decision = router.dispatch_decision(method, path)
        calls.clear()
        served = request(router, path, method)
        label = (method, path)
        assert served["status"] == STATUS[decision["kind"]], label
        if decision["kind"] == "match":
            expected_tag = TAGS[routes.index(decision["route"])]
            assert [(tag, params) for tag, _m, params in calls] == [(expected_tag, decision["path_params"])], label
        else:
            assert calls == [], label
        if decision["kind"] in ("options", "method_not_allowed"):
            assert served["headers"]["allow"] == ", ".join(decision["allow"]), label
        if decision["kind"] == "redirect":
            assert decision == {"kind": "redirect", "location": served["headers"]["location"]}, label
        if decision["kind"] == "not_found":
            assert decision == {"kind": "not_found"}, label


def test_decision_is_pure_and_returns_fresh_results():
    calls = []
    router, routes = build(calls)
    first = router.dispatch_decision("GET", "/users/ann")
    first["path_params"]["user_id"] = "mutated"
    first["kind"] = "not_found"
    second = router.dispatch_decision("GET", "/users/ann")
    assert second["kind"] == "match" and second["path_params"] == {"user_id": "ann"}
    allow = router.dispatch_decision("OPTIONS", "/users/ann")
    allow["allow"].append("X")
    assert router.dispatch_decision("OPTIONS", "/users/ann")["allow"] == ["DELETE", "GET", "HEAD"]
    assert router.dispatch_decision("GET", "/items/3") == router.dispatch_decision("GET", "/items/3")
    assert request(router, "/users/ann")["status"] == 200
    assert calls == [("user", "GET", {"user_id": "ann"})]


def test_generated_urls_resolve_to_their_routes():
    calls = []
    router, routes = build(calls)
    cases = [("home", {}, 0, {}), ("users", {}, 1, {}), ("user", {"user_id": "ann"}, 2, {"user_id": "ann"}),
             ("item", {"item_id": 30}, 4, {"item_id": 30}), ("docs", {}, 6, {})]
    for name, params, index, expected in cases:
        url = router.url_for(name, **params)
        result = router.dispatch_decision("GET", url)
        assert result["kind"] == "match" and result["route"] is routes[index], url
        assert result["path_params"] == expected, url
        stripped = router.url_for(name, slash_policy="strip", **params)
        if stripped != url:
            assert router.dispatch_decision("GET", stripped) == {"kind": "redirect", "location": url}, stripped
    batch = router.url_batch([{"name": "user", "user_id": "ann"}, {"name": "item", "item_id": 5},
                              {"name": "docs"}])
    assert [router.dispatch_decision("GET", url)["kind"] for url in batch] == ["match", "match", "match"]
    assert router.dispatch_decision("GET", router.url_for("file", fname="f")) == {
        "kind": "method_not_allowed", "allow": ["PUT"]}
    served = router.dispatch_decision("PUT", router.url_for("file", fname="f"))
    assert served["kind"] == "match" and served["route"] is routes[7]


def test_decision_arguments_are_validated():
    router, _routes = build([])
    for method, path in [(5, "/"), (None, "/"), (b"GET", "/"), ("GET", None), ("GET", b"/"), ("GET", 3)]:
        with pytest.raises(TypeError):
            router.dispatch_decision(method, path)
    for path in ["", "users", "users/", "?x=1"]:
        with pytest.raises(ValueError):
            router.dispatch_decision("GET", path)


def test_decision_is_keyword_compatible_and_existing_apis_are_unchanged():
    calls = []
    router, routes = build(calls)
    assert router.dispatch_decision(method="GET", path="/users/ann")["route"] is routes[2]
    assert router.url_for("user", user_id="ann") == "/users/ann"
    assert request(router, "/docs", "GET")["status"] == 307
    assert request(router, "/files/a/", "GET")["headers"]["allow"] == "PUT"
