"""Future 3: Router(case_sensitive=False) matches the literal parts of routes case-insensitively."""

import asyncio

import pytest

from router import Route, Router


def request(router, path="/", method="GET", query=b""):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
             "method": method, "scheme": "http", "path": path,
             "raw_path": path.encode(), "query_string": query, "headers": [],
             "server": ("test.local", 80)}
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    asyncio.run(router(scope, receive, send))
    starts = [m for m in messages if m["type"] == "http.response.start"]
    bodies = [m for m in messages if m["type"] == "http.response.body"]
    assert starts, "router sent no http.response.start"
    return {"status": starts[-1]["status"],
            "headers": {k.decode().lower(): v.decode() for k, v in starts[-1]["headers"]},
            "body": b"".join(m.get("body", b"") for m in bodies)}


def tagged(tag, calls):
    async def app(scope, receive, send):
        calls.append((tag, scope["method"], dict(scope.get("path_params") or {})))
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"x-tag", tag.encode())]})
        await send({"type": "http.response.body", "body": tag.encode()})
    return app


def build(calls, **options):
    return Router([
        Route("/Users", tagged("users", calls), name="users"),
        Route("/Users/{user_id}", tagged("user", calls), name="user"),
        Route("/Items/{item_id:int}", tagged("item", calls), name="item"),
        Route("/Items/{item_id:int}", tagged("item-del", calls), methods=["DELETE"]),
        Route("/Docs/", tagged("docs", calls), name="docs"),
        Route("/Strip", tagged("strip", calls), name="strip"),
        Route("/Order/{x}", tagged("order-first", calls)),
        Route("/order/fixed", tagged("order-second", calls)),
        Route("/Files/{fname}/Meta", tagged("meta", calls), name="meta"),
    ], **options)


# (method, path, query, status, tag-or-location-or-allow, path_params)
FOLDED = [
    ("GET", "/Users", b"", 200, "users", {}),
    ("GET", "/users", b"", 200, "users", {}),
    ("GET", "/USERS", b"", 200, "users", {}),
    ("HEAD", "/uSeRs", b"", 200, "users", {}),
    ("GET", "/users/Ann", b"", 200, "user", {"user_id": "Ann"}),
    ("GET", "/USERS/ANN", b"", 200, "user", {"user_id": "ANN"}),
    ("GET", "/uSeRs/aNn", b"x=1", 200, "user", {"user_id": "aNn"}),
    ("GET", "/items/5", b"", 200, "item", {"item_id": 5}),
    ("GET", "/ITEMS/12", b"", 200, "item", {"item_id": 12}),
    ("DELETE", "/iTEMS/5", b"", 200, "item-del", {"item_id": 5}),
    ("PUT", "/ITEMS/5", b"", 405, "DELETE, GET, HEAD", None),
    ("OPTIONS", "/items/5", b"", 204, "DELETE, GET, HEAD", None),
    ("OPTIONS", "/ITEMS/5", b"", 204, "DELETE, GET, HEAD", None),
    ("GET", "/items/x", b"", 404, None, None),
    ("GET", "/Docs/", b"", 200, "docs", {}),
    ("GET", "/docs/", b"", 200, "docs", {}),
    ("GET", "/DOCS/", b"", 200, "docs", {}),
    ("GET", "/docs", b"", 307, "/docs/", None),
    ("GET", "/DoCs", b"k=v", 307, "/DoCs/?k=v", None),
    ("HEAD", "/Docs", b"", 307, "/Docs/", None),
    ("GET", "/strip", b"", 200, "strip", {}),
    ("GET", "/STRIP/", b"", 307, "/STRIP", None),
    ("GET", "/sTrIp/", b"a=1&b=2", 307, "/sTrIp?a=1&b=2", None),
    ("GET", "/order/fixed", b"", 200, "order-first", {"x": "fixed"}),
    ("GET", "/ORDER/fixed", b"", 200, "order-first", {"x": "fixed"}),
    ("GET", "/order/other", b"", 200, "order-first", {"x": "other"}),
    ("GET", "/files/Report/meta", b"", 200, "meta", {"fname": "Report"}),
    ("GET", "/FILES/Report/META", b"", 200, "meta", {"fname": "Report"}),
    ("GET", "/files/Report/Meta/", b"", 307, "/files/Report/Meta", None),
    ("GET", "/nothing", b"", 404, None, None),
    ("GET", "/users/ann/extra", b"", 404, None, None),
    ("GET", "/USERS/", b"", 307, "/USERS", None),
]

# Same request table with the default exact-case matching.
EXACT = [
    ("GET", "/Users", b"", 200, "users", {}),
    ("GET", "/users", b"", 404, None, None),
    ("GET", "/USERS", b"", 404, None, None),
    ("HEAD", "/uSeRs", b"", 404, None, None),
    ("GET", "/Users/Ann", b"", 200, "user", {"user_id": "Ann"}),
    ("GET", "/users/Ann", b"", 404, None, None),
    ("GET", "/Items/5", b"", 200, "item", {"item_id": 5}),
    ("GET", "/items/5", b"", 404, None, None),
    ("PUT", "/Items/5", b"", 405, "DELETE, GET, HEAD", None),
    ("PUT", "/items/5", b"", 404, None, None),
    ("OPTIONS", "/Items/5", b"", 204, "DELETE, GET, HEAD", None),
    ("OPTIONS", "/items/5", b"", 404, None, None),
    ("GET", "/docs", b"", 404, None, None),
    ("GET", "/Docs", b"k=v", 307, "/Docs/?k=v", None),
    ("GET", "/Docs/", b"", 200, "docs", {}),
    ("GET", "/docs/", b"", 404, None, None),
    ("GET", "/Strip/", b"", 307, "/Strip", None),
    ("GET", "/strip/", b"", 404, None, None),
    ("GET", "/order/fixed", b"", 200, "order-second", {}),
    ("GET", "/Order/fixed", b"", 200, "order-first", {"x": "fixed"}),
    ("GET", "/Files/Report/Meta", b"", 200, "meta", {"fname": "Report"}),
    ("GET", "/files/Report/meta", b"", 404, None, None),
]


def check(router, calls, rows):
    for method, path, query, status, detail, params in rows:
        calls.clear()
        result = request(router, path, method, query)
        label = (method, path)
        assert result["status"] == status, label
        if status == 200:
            assert result["headers"]["x-tag"] == detail, label
            assert calls == [(detail, method, params)], label
            if method == "HEAD":
                assert result["body"] == b"", label
        else:
            assert calls == [], label
        if status in (204, 405):
            assert result["headers"]["allow"] == detail, label
        if status == 307:
            assert result["headers"]["location"] == detail, label
        if status == 404:
            assert result["body"] == b"Not Found", label
            assert "location" not in result["headers"], label


def test_case_insensitive_router_handles_every_outcome():
    calls = []
    check(build(calls, case_sensitive=False), calls, FOLDED)


def test_case_folding_preserves_the_redirect_rule_for_a_method_miss():
    calls = []
    exact = request(build(calls), "/Docs", "POST", b"k=v")
    folded = request(build(calls, case_sensitive=False), "/docs", "POST", b"k=v")
    assert calls == []
    assert exact["status"] in (307, 404)
    if exact["status"] == 307:
        assert exact["headers"]["location"] == "/Docs/?k=v"
        exact["headers"]["location"] = "/docs/?k=v"
    assert folded == exact


@pytest.mark.parametrize("options", [{}, {"case_sensitive": True}])
def test_default_router_keeps_exact_case_matching(options):
    calls = []
    check(build(calls, **options), calls, EXACT)


@pytest.mark.parametrize("options", [{}, {"case_sensitive": True}, {"case_sensitive": False}])
def test_url_generation_is_unchanged_and_round_trips(options):
    router = build([], **options)
    assert router.url_for("users") == "/Users"
    assert router.url_for("user", user_id="Ann") == "/Users/Ann"
    assert router.url_for("item", item_id=7, query={"q": "x"}) == "/Items/7?q=x"
    assert router.url_for("docs", slash_policy="strip") == "/Docs"
    assert router.url_for("meta", fname="Zed", path_prefix="/P") == "/P/Files/Zed/Meta"
    assert router.url_batch([{"name": "users"}, {"name": "user", "user_id": "bob"}]) == [
        "/Users", "/Users/bob"]
    assert router.url_batch([{"name": "item", "item_id": 3}], return_descriptors=True) == [
        {"name": "item", "url": "/Items/3"}]
    calls = []
    served = build(calls, **options)
    for name, params, tag in [("users", {}, "users"), ("user", {"user_id": "Ann"}, "user"),
                              ("item", {"item_id": 7}, "item"), ("strip", {}, "strip")]:
        result = request(served, router.url_for(name, **params))
        assert result["status"] == 200 and result["headers"]["x-tag"] == tag


def test_url_for_errors_are_unchanged_when_case_insensitive():
    from router import NoMatchFound
    router = build([], case_sensitive=False)
    with pytest.raises(NoMatchFound):
        router.url_for("USERS")
    with pytest.raises(NoMatchFound):
        router.url_for("user")
    with pytest.raises(NoMatchFound):
        router.url_for("item", item_id="x")


def test_redirects_respect_the_redirect_slashes_switch_when_case_insensitive():
    calls = []
    router = build(calls, case_sensitive=False, redirect_slashes=False)
    assert request(router, "/docs")["status"] == 404
    assert request(router, "/STRIP/")["status"] == 404
    assert request(router, "/DOCS/")["status"] == 200


@pytest.mark.parametrize("bad", [None, 0, 1, "no", "false", [], ()])
def test_non_bool_case_sensitive_is_rejected_at_construction(bad):
    with pytest.raises(TypeError):
        build([], case_sensitive=bad)
