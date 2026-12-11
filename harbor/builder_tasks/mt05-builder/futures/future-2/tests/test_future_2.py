"""Future 2: Router(implicit_head=..., implicit_options=...) controls implicit method handling."""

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
    bodies = [m for m in messages if m["type"] == "http.response.body"]
    assert starts, "router sent no http.response.start"
    return {"status": starts[-1]["status"],
            "headers": {k.decode().lower(): v.decode() for k, v in starts[-1]["headers"]},
            "body": b"".join(m.get("body", b"") for m in bodies)}


def tagged(tag, calls):
    async def app(scope, receive, send):
        calls.append((tag, scope["method"]))
        await send({"type": "http.response.start", "status": 200,
                    "headers": [(b"x-tag", tag.encode())]})
        await send({"type": "http.response.body", "body": tag.encode()})
    return app


def build(calls, **options):
    return Router([
        Route("/a", tagged("a", calls)),
        Route("/b", tagged("b", calls), methods=["get"]),
        Route("/c", tagged("c", calls), methods=["POST"]),
        Route("/d", tagged("d", calls), methods=["GET", "HEAD"]),
        Route("/e", tagged("e", calls), methods=["GET", "POST"]),
        Route("/s", tagged("s-get", calls)),
        Route("/s", tagged("s-post", calls), methods=["POST"]),
        Route("/slash/", tagged("slash", calls)),
        Route("/post-slash/", tagged("post-slash", calls), methods=["POST"]),
        Route("/opt", tagged("opt", calls), methods=["GET", "OPTIONS"]),
        Route("/n/{n:int}", tagged("n", calls)),
    ], **options)


MODES = [(True, True), (True, False), (False, True), (False, False)]


def options_for(head, opts):
    return {"implicit_head": head, "implicit_options": opts}


@pytest.mark.parametrize("head,opts", MODES)
def test_head_dispatch_and_advertisement(head, opts):
    calls = []
    router = build(calls, **options_for(head, opts))
    for path in ("/a", "/b", "/slash/", "/n/4"):
        calls.clear()
        result = request(router, path, "HEAD")
        if head:
            assert result["status"] == 200, path
            assert result["body"] == b"" and calls and calls[0][1] == "HEAD", path
        else:
            assert result["status"] == 405, path
            assert result["headers"]["allow"] == "GET", path
            assert result["status"] == 405, path
            assert calls == [], path
    # An explicitly declared HEAD method is never affected.
    calls.clear()
    declared = request(router, "/d", "HEAD")
    assert declared["status"] == 200 and declared["body"] == b"" and calls == [("d", "HEAD")]
    # HEAD on a route that does not serve GET is a plain method miss either way.
    miss = request(router, "/c", "HEAD")
    assert miss["status"] == 405 and miss["headers"]["allow"] == "POST"
    # GET itself is untouched.
    calls.clear()
    got = request(router, "/a")
    assert got["status"] == 200 and got["body"] == b"a" and calls == [("a", "GET")]
    if not head:
        multi = request(router, "/e", "HEAD")
        assert multi["status"] == 405 and multi["headers"]["allow"] == "GET, POST"


@pytest.mark.parametrize("head,opts", MODES)
def test_allow_header_of_method_misses_follows_the_head_policy(head, opts):
    router = build([], **options_for(head, opts))
    implicit = ", HEAD" if head else ""
    expected = {"/a": "GET" + implicit, "/b": "GET" + implicit, "/c": "POST", "/d": "GET, HEAD",
                "/s": "GET" + implicit + ", POST", "/slash/": "GET" + implicit,
                "/n/9": "GET" + implicit}
    for path, allow in expected.items():
        result = request(router, path, "DELETE")
        assert result["status"] == 405, path
        assert result["headers"]["allow"] == allow, path
        assert result["status"] == 405, path
    if not head:
        assert request(router, "/e", "DELETE")["headers"]["allow"] == "GET, POST"
    assert request(router, "/opt", "DELETE")["status"] == 405
    assert {"GET", "OPTIONS"} <= set(request(router, "/opt", "DELETE")["headers"]["allow"].split(", "))


@pytest.mark.parametrize("head,opts", MODES)
def test_options_reply_follows_the_options_policy(head, opts):
    calls = []
    router = build(calls, **options_for(head, opts))
    implicit = ", HEAD" if head else ""
    expected = {"/a": "GET" + implicit, "/c": "POST", "/d": "GET, HEAD",
                "/s": "GET" + implicit + ", POST", "/n/3": "GET" + implicit}
    for path, allow in expected.items():
        result = request(router, path, "OPTIONS")
        assert result["headers"]["allow"] == allow, path
        if opts:
            assert result["status"] == 204, path
        else:
            assert result["status"] == 405, path
    assert calls == []
    # A route that declares OPTIONS is dispatched in every mode.
    declared = request(router, "/opt", "OPTIONS")
    assert declared["status"] == 200 and calls == [("opt", "OPTIONS")]
    # Unknown paths never turn into 204 or 405.
    assert request(router, "/zzz", "OPTIONS")["status"] == 404


@pytest.mark.parametrize("head,opts", MODES)
def test_slash_redirects_probe_with_the_same_policy(head, opts):
    calls = []
    router = build(calls, **options_for(head, opts))
    get = request(router, "/slash", "GET")
    assert get["status"] == 307 and get["headers"]["location"] == "/slash/"
    post = request(router, "/post-slash", "POST")
    assert post["status"] == 307 and post["headers"]["location"] == "/post-slash/"
    probe = request(router, "/slash", "HEAD")
    if head:
        assert probe["status"] == 307 and probe["headers"]["location"] == "/slash/"
    else:
        assert probe["status"] == 404 and probe["body"] == b"Not Found"
    declared = request(router, "/d/", "HEAD")
    assert declared["status"] == 307 and declared["headers"]["location"] == "/d"
    # The switches do not change the existing redirect rule for non-HEAD methods.
    baseline = build([])
    for method in ("GET", "OPTIONS"):
        assert request(router, "/post-slash", method) == request(baseline, "/post-slash", method)
    assert calls == []


def test_defaults_are_the_canonical_behavior():
    for options in ({}, {"implicit_head": True, "implicit_options": True}):
        calls = []
        router = build(calls, **options)
        assert request(router, "/a", "HEAD")["status"] == 200
        assert request(router, "/a", "OPTIONS")["headers"]["allow"] == "GET, HEAD"
        assert request(router, "/a", "OPTIONS")["status"] == 204
        assert request(router, "/slash", "HEAD")["status"] == 307
        assert request(router, "/c", "GET")["headers"]["allow"] == "POST"


def test_each_flag_is_independent_when_the_other_is_omitted():
    only_head = build([], implicit_head=False)
    assert request(only_head, "/a", "HEAD")["status"] == 405
    assert request(only_head, "/a", "OPTIONS")["status"] == 204
    assert request(only_head, "/a", "OPTIONS")["headers"]["allow"] == "GET"
    only_options = build([], implicit_options=False)
    assert request(only_options, "/a", "HEAD")["status"] == 200
    assert request(only_options, "/a", "OPTIONS")["status"] == 405
    assert request(only_options, "/a", "OPTIONS")["headers"]["allow"] == "GET, HEAD"


@pytest.mark.parametrize("option", ["implicit_head", "implicit_options"])
@pytest.mark.parametrize("bad", [None, 0, 1, "yes", "false", [], ()])
def test_non_bool_flags_are_rejected_at_construction(option, bad):
    with pytest.raises(TypeError):
        Router([Route("/a", tagged("a", []))], **{option: bad})
