"""Future 1: Router(mount_prefix=...) mounts the whole router under a path prefix."""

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


def routes(calls):
    return [Route("/", tagged("home", calls), name="home"),
            Route("/users/", tagged("users", calls), name="users"),
            Route("/users/{user_id}", tagged("user", calls), name="user"),
            Route("/items/{item_id:int}", tagged("item", calls), name="item"),
            Route("/items/{item_id:int}", tagged("item-write", calls), methods=["POST", "put"]),
            Route("/items/{item_id:int}", tagged("item-del", calls), methods=["DELETE"]),
            Route("/docs", tagged("docs", calls), name="docs")]


PREFIXES = ["/api", "/api/v1"]

# (method, path relative to the mount, query string)
TABLE = [("GET", "/", b""), ("HEAD", "/", b""), ("OPTIONS", "/", b""), ("POST", "/", b""),
         ("GET", "/users/", b"a=1&b=2"), ("GET", "/users", b"a=1&b=2"),
         ("GET", "/users/ann", b""), ("HEAD", "/users/ann", b""),
         ("PUT", "/users/ann", b""), ("OPTIONS", "/users/ann", b""),
         ("GET", "/users/ann/", b"x=1"), ("GET", "/items/7", b"q=z"),
         ("POST", "/items/7", b""), ("DELETE", "/items/7", b""),
         ("PATCH", "/items/7", b""), ("PUT", "/items/7", b""), ("OPTIONS", "/items/7", b""),
         ("GET", "/items/x", b""), ("GET", "/docs", b""), ("GET", "/docs/", b"k=v"),
         ("HEAD", "/docs/", b""), ("GET", "/missing", b""), ("GET", "/users/ann/x", b"")]


@pytest.mark.parametrize("prefix", PREFIXES)
def test_every_dispatch_outcome_under_the_mount_matches_the_unmounted_router(prefix):
    plain_calls, mounted_calls = [], []
    plain = Router(routes(plain_calls))
    mounted = Router(routes(mounted_calls), mount_prefix=prefix)
    for method, relative, query in TABLE:
        spellings = [prefix, prefix + "/"] if relative == "/" else [prefix + relative]
        for full in spellings:
            plain_calls.clear()
            mounted_calls.clear()
            expected = request(plain, relative, method, query)
            actual = request(mounted, full, method, query)
            label = (method, full)
            assert actual["status"] == expected["status"], label
            assert actual["body"] == expected["body"], label
            assert mounted_calls == plain_calls, label
            for header in ("allow", "x-tag", "content-type"):
                assert actual["headers"].get(header) == expected["headers"].get(header), (label, header)
            if expected["status"] == 307:
                assert actual["headers"]["location"] == prefix + expected["headers"]["location"], label
            else:
                assert "location" not in actual["headers"], label


@pytest.mark.parametrize("prefix", PREFIXES)
def test_published_dispatch_values_under_the_mount(prefix):
    calls = []
    router = Router(routes(calls), mount_prefix=prefix)
    assert request(router, prefix + "/users/ann")["headers"]["x-tag"] == "user"
    assert calls == [("user", "GET", {"user_id": "ann"})]
    assert request(router, prefix + "/items/7", "PATCH")["headers"]["allow"] == "DELETE, GET, HEAD, POST, PUT"
    assert request(router, prefix + "/items/7", "OPTIONS")["status"] == 204
    head = request(router, prefix + "/users/ann", "HEAD")
    assert head["status"] == 200 and head["body"] == b""
    moved = request(router, prefix + "/users", query=b"a=1")
    assert moved["status"] == 307 and moved["headers"]["location"] == prefix + "/users/?a=1"
    moved = request(router, prefix + "/docs/")
    assert moved["status"] == 307 and moved["headers"]["location"] == prefix + "/docs"
    assert request(router, prefix + "/")["headers"]["x-tag"] == "home"
    assert request(router, prefix)["headers"]["x-tag"] == "home"


@pytest.mark.parametrize("prefix", PREFIXES)
def test_paths_outside_the_mount_are_plain_not_found(prefix):
    calls = []
    router = Router(routes(calls), mount_prefix=prefix)
    outside = ["/", "/users/ann", "/users/", "/docs", "/items/7", prefix[:-1], prefix + "x",
               prefix + "x/users/ann", prefix.upper() + "/users/ann", "/other" + prefix + "/users/ann",
               "/zzz/users/ann", prefix.rsplit("/", 1)[0] + "/users/ann"]
    for path in outside:
        for method in ("GET", "POST", "OPTIONS"):
            result = request(router, path, method, b"a=1")
            assert result["status"] == 404, (method, path)
            assert result["body"] == b"Not Found", (method, path)
            assert "location" not in result["headers"] and "allow" not in result["headers"], (method, path)
    assert calls == []


@pytest.mark.parametrize("prefix", PREFIXES)
def test_slash_redirects_can_be_disabled_under_the_mount(prefix):
    calls = []
    router = Router(routes(calls), redirect_slashes=False, mount_prefix=prefix)
    assert request(router, prefix + "/users")["status"] == 404
    assert request(router, prefix + "/docs/")["status"] == 404
    assert request(router, prefix + "/users/")["status"] == 200


@pytest.mark.parametrize("prefix", PREFIXES)
def test_url_for_places_the_mount_outermost(prefix):
    router = Router(routes([]), mount_prefix=prefix)
    scope = {"scheme": "https", "server": ("example.test", 443), "path_params": {"user_id": "zed"}}
    cases = [
        (("home",), {}, prefix),
        (("users",), {}, prefix + "/users/"),
        (("user",), {"user_id": "ann"}, prefix + "/users/ann"),
        (("item",), {"item_id": 7, "query": {"q": "1"}}, prefix + "/items/7?q=1"),
        (("user",), {"user_id": "ann", "path_prefix": "/v1"}, prefix + "/v1/users/ann"),
        (("user",), {"user_id": "ann", "path_default": "/d"}, prefix + "/d/users/ann"),
        (("user",), {"user_id": "ann", "path_segments": ["edit", "a b"]}, prefix + "/users/ann/edit/a%20b"),
        (("user",), {"user_id": "ann", "slash_policy": "add"}, prefix + "/users/ann/"),
        (("users",), {"slash_policy": "strip"}, prefix + "/users"),
        (("home",), {"slash_policy": "add"}, prefix + "/"),
        (("home",), {"slash_policy": "strip"}, prefix),
        (("user",), {"user_id": "ann", "fragment": "top", "query": [("k", "v"), ("k", "w")]},
         prefix + "/users/ann?k=v&k=w#top"),
        (("user",), {"user_id": "ann", "base_url": "https://x.test/base"},
         "https://x.test/base" + prefix + "/users/ann"),
        (("user",), {"request_scope": scope}, "https://example.test" + prefix + "/users/zed"),
        (("home",), {"request_scope": scope, "query": {"a": "b"}}, "https://example.test" + prefix + "?a=b"),
    ]
    for args, kwargs, expected in cases:
        assert router.url_for(*args, **kwargs) == expected, (args, kwargs)


@pytest.mark.parametrize("prefix", PREFIXES)
def test_generated_paths_round_trip_through_the_mounted_dispatch(prefix):
    calls = []
    router = Router(routes(calls), mount_prefix=prefix)
    for name, params, expected_tag in [("home", {}, "home"), ("users", {}, "users"),
                                       ("user", {"user_id": "ann"}, "user"),
                                       ("item", {"item_id": 12}, "item"), ("docs", {}, "docs")]:
        url = router.url_for(name, **params)
        assert url.startswith(prefix)
        result = request(router, url)
        assert result["status"] == 200 and result["headers"]["x-tag"] == expected_tag, url


@pytest.mark.parametrize("prefix", PREFIXES)
def test_url_batch_uses_the_mount_for_every_entry(prefix):
    router = Router(routes([]), mount_prefix=prefix)
    scope = {"scheme": "http", "server": ("test.local", 8080), "query_string": b"lang=en",
             "path_params": {"user_id": "zed"}}
    entries = [{"name": "home"}, {"name": "user", "user_id": "ann"},
               {"name": "item", "item_id": 3, "query": {"q": "1"}},
               {"name": "user", "user_id": "bob", "path_prefix": "/v2"}]
    assert router.url_batch(entries) == [prefix, prefix + "/users/ann", prefix + "/items/3?q=1",
                                         prefix + "/v2/users/bob"]
    # A path default retains the unmounted router's existing root join behavior.
    plain = Router(routes([]))
    plain_root, = plain.url_batch([{"name": "home"}], path_default="/d")
    assert router.url_batch(entries, path_default="/d") == [
        prefix + plain_root, prefix + "/d/users/ann", prefix + "/d/items/3?q=1", prefix + "/v2/users/bob"]
    base = "http://test.local:8080" + prefix
    assert router.url_batch([{"name": "user"}, {"name": "home"}], request_scope=scope,
                            return_descriptors=True) == [
        {"name": "user", "url": base + "/users/zed?lang=en"},
        {"name": "home", "url": base + "?lang=en"}]
    assert router.url_batch(entries, query_overlay=[("o", "1")]) == [
        prefix + "?o=1", prefix + "/users/ann?o=1", prefix + "/items/3?q=1&o=1", prefix + "/v2/users/bob?o=1"]


def test_url_errors_are_unchanged_under_the_mount():
    from router import NoMatchFound
    router = Router(routes([]), mount_prefix="/api")
    with pytest.raises(NoMatchFound):
        router.url_for("nope")
    with pytest.raises(NoMatchFound):
        router.url_for("user")
    with pytest.raises(NoMatchFound):
        router.url_for("home", extra=1)
    with pytest.raises(ValueError):
        router.url_for("home", slash_policy="sideways")
    with pytest.raises(ValueError):
        router.url_for("home", path_prefix="/../x")


@pytest.mark.parametrize("bad", ["", "/", "api", "/api/", "//api", "/api//v1", "/api/../x",
                                 "/api/./x", "/.", "/api/..", "/api/v1/", 5, b"/api", ["/api"]])
def test_invalid_mount_prefix_is_rejected_at_construction(bad):
    with pytest.raises(ValueError):
        Router(routes([]), mount_prefix=bad)


@pytest.mark.parametrize("good", ["/api", "/api/v1", "/v1.0", "/a-b/c_d"])
def test_valid_mount_prefix_is_accepted(good):
    router = Router(routes([]), mount_prefix=good)
    assert router.url_for("home") == good


@pytest.mark.parametrize("extra", [{}, {"mount_prefix": None}])
def test_without_a_mount_prefix_everything_is_canonical(extra):
    calls = []
    router = Router(routes(calls), **extra)
    assert request(router, "/users/ann")["headers"]["x-tag"] == "user"
    assert request(router, "/api/users/ann")["status"] == 404
    assert request(router, "/users")["headers"]["location"] == "/users/"
    assert request(router, "/items/7", "PATCH")["headers"]["allow"] == "DELETE, GET, HEAD, POST, PUT"
    assert router.url_for("user", user_id="ann") == "/users/ann"
    assert router.url_for("home") == "/"
    assert router.url_batch([{"name": "home"}]) == ["/"]
