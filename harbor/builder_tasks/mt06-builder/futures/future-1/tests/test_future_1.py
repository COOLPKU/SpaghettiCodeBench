"""Future 1: skip_paths opt-out on every middleware."""
import asyncio
import gzip

import pytest

KINDS = ["headers", "cors", "gzip", "body_limit", "exception"]


def _classes():
    import edgeflow

    return {
        "headers": edgeflow.HeadersMiddleware,
        "cors": edgeflow.CORSMiddleware,
        "gzip": edgeflow.GZipMiddleware,
        "body_limit": edgeflow.BodyLimitMiddleware,
        "exception": edgeflow.ExceptionMiddleware,
    }


def _build(kind, app, **extra):
    cls = _classes()[kind]
    if kind == "headers":
        return cls(app, additions=[("x-added", "1")], **extra)
    if kind == "cors":
        return cls(app, origins=["https://ok.test"], methods=["GET"], **extra)
    if kind == "gzip":
        return cls(app, minimum_size=10, maximum_size=2500, **extra)
    if kind == "body_limit":
        return cls(app, 5, **extra)
    return cls(app, **extra)


def _drive(mw, scope, receive=None):
    sent = []

    async def send(message):
        sent.append(message)

    async def default_receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    asyncio.run(mw(scope, receive or default_receive, send))
    return sent


def _scope(kind, path="/health"):
    scope = {"type": "http", "method": "GET", "headers": []}
    if path is not None:
        scope["path"] = path
    if kind == "cors":
        scope["headers"] = [(b"origin", b"https://ok.test")]
    elif kind == "gzip":
        scope["headers"] = [(b"accept-encoding", b"gzip")]
    elif kind == "body_limit":
        scope["headers"] = [(b"content-length", b"100")]
    return scope


def _make_app(kind, calls):
    async def app(scope, receive, send):
        calls.append(scope)
        if kind == "exception":
            raise ValueError("boom")
        if kind == "body_limit":
            return
        body = b"x" * 1000 if kind == "gzip" else b"ok"
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": body})

    return app


def _engaged(kind, path, skip_paths):
    """True when the middleware did its own work for this request."""
    calls = []
    mw = _build(kind, _make_app(kind, calls), skip_paths=skip_paths)
    scope = _scope(kind, path)
    if kind == "body_limit":
        from edgeflow import BodyTooLarge

        try:
            _drive(mw, scope)
        except BodyTooLarge:
            assert not calls
            return True
        assert calls
        return False
    if kind == "exception":
        try:
            sent = _drive(mw, scope)
        except ValueError:
            assert calls
            return False
        assert sent[0]["status"] == 400
        return True
    sent = _drive(mw, scope)
    headers = sent[0]["headers"]
    if kind == "headers":
        return (b"x-added", b"1") in headers
    if kind == "cors":
        return (b"access-control-allow-origin", b"https://ok.test") in headers
    return (b"content-encoding", b"gzip") in headers


@pytest.mark.parametrize("kind", KINDS)
def test_skipped_path_reaches_app_with_identical_objects(kind):
    seen = []

    async def app(scope, receive, send):
        seen.append((scope, receive, send))

    mw = _build(kind, app, skip_paths=["/health", "/static/app.js"])
    scope = _scope(kind, "/static/app.js")
    scope["headers"] = list(scope["headers"]) + [(b"x-keep", b"1")]
    original_headers = list(scope["headers"])
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(mw(scope, receive, send))
    assert len(seen) == 1
    assert seen[0][0] is scope and seen[0][1] is receive and seen[0][2] is send
    assert scope["headers"] == original_headers
    assert sent == []


@pytest.mark.parametrize("kind", KINDS)
def test_skipped_path_is_bypassed_and_other_paths_keep_published_behavior(kind):
    assert _engaged(kind, "/health", ["/health"]) is False
    assert _engaged(kind, "/api", ["/health"]) is True
    assert _engaged(kind, "/health", []) is True
    assert _engaged(kind, "/health", ()) is True


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("path", ["/health/", "/Health", "/healthz", "/health?x=1", "/health/ok", "/", ""])
def test_path_match_is_exact(kind, path):
    assert _engaged(kind, path, ["/health"]) is True


@pytest.mark.parametrize("kind", KINDS)
def test_scope_without_path_is_never_skipped(kind):
    assert _engaged(kind, None, ["/health", "/"]) is True


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("container", [list, tuple, set, frozenset])
def test_accepted_collection_types_and_multiple_entries(kind, container):
    skip = container(["/a", "/health", "/z"])
    assert _engaged(kind, "/health", skip) is False
    assert _engaged(kind, "/a", skip) is False
    assert _engaged(kind, "/b", skip) is True


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize(
    "bad",
    [
        pytest.param("/health", id="bare-str"),
        pytest.param(b"/health", id="bare-bytes"),
        pytest.param("", id="empty-str"),
        pytest.param(["health"], id="no-leading-slash"),
        pytest.param(["/ok", ""], id="empty-entry"),
        pytest.param([""], id="only-empty-entry"),
        pytest.param([b"/health"], id="bytes-entry"),
        pytest.param([None], id="none-entry"),
        pytest.param([1], id="int-entry"),
        pytest.param(None, id="none"),
        pytest.param(5, id="int"),
        pytest.param(iter(["/a"]), id="iterator"),
        pytest.param({"/a": 1}.keys(), id="dict-keys"),
    ],
)
def test_invalid_skip_paths_raise_value_error_at_construction(kind, bad):
    async def app(scope, receive, send):
        pass

    with pytest.raises(ValueError):
        _build(kind, app, skip_paths=bad)


@pytest.mark.parametrize("kind", KINDS)
def test_empty_and_default_skip_paths_are_valid(kind):
    async def app(scope, receive, send):
        pass

    _build(kind, app)
    _build(kind, app, skip_paths=())
    _build(kind, app, skip_paths=[])
    _build(kind, app, skip_paths=frozenset())


@pytest.mark.parametrize("kind", KINDS)
def test_non_http_scope_is_still_forwarded_with_identical_receive(kind):
    seen = []

    async def app(scope, receive, send):
        seen.append((scope, receive))

    async def receive():
        return {"type": "lifespan.startup"}

    sent = []

    async def send(message):
        sent.append(message)

    scope = {"type": "lifespan", "path": "/health"}
    asyncio.run(_build(kind, app, skip_paths=["/health"])(scope, receive, send))
    assert seen == [(scope, receive)] and seen[0][1] is receive
    assert sent == []


def test_headers_skipped_path_applies_no_shaping_but_active_path_does():
    from edgeflow import HeadersMiddleware

    raw = [(b"z-last", b"  v  "), (b"bad name", b"x"), (b"X-Drop", b"1"), (b"x-version", b"1"), (b"a-first", b"a")]
    request_seen = []

    async def app(scope, receive, send):
        request_seen.append(list(scope["headers"]))
        await send({"type": "http.response.start", "status": 200, "headers": list(raw)})
        await send({"type": "http.response.body", "body": b""})

    mw = HeadersMiddleware(
        app,
        additions=[("x-add", "1")],
        removals=["x-drop"],
        replacements=[("x-version", "2")],
        append=[("x-tag", "t")],
        request_additions=[("x-trace", "abc")],
        skip_paths=["/health"],
    )
    skipped = _drive(mw, {"type": "http", "method": "GET", "path": "/health", "headers": [(b"x-orig", b"1")]})
    assert skipped[0]["headers"] == raw
    assert request_seen[-1] == [(b"x-orig", b"1")]

    active = _drive(mw, {"type": "http", "method": "GET", "path": "/api", "headers": [(b"x-orig", b"1")]})
    names = [name.lower() for name, value in active[0]["headers"]]
    assert names == sorted(names)
    assert (b"x-version", b"2") in active[0]["headers"]
    assert (b"x-add", b"1") in active[0]["headers"]
    assert (b"x-tag", b"t") in active[0]["headers"]
    assert [value for name, value in active[0]["headers"] if name.lower() == b"z-last"] == [b"v"]
    assert not [name for name, value in active[0]["headers"] if name == b"x-drop" or b" " in name]
    assert request_seen[-1] == [(b"x-orig", b"1"), (b"x-trace", b"abc")]


def test_cors_skipped_preflight_reaches_app_and_active_preflight_does_not():
    from edgeflow import CORSMiddleware

    called = []

    async def app(scope, receive, send):
        called.append(scope["path"])
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-app", b"1")]})
        await send({"type": "http.response.body", "body": b"app"})

    mw = CORSMiddleware(app, origins=["https://ok.test"], methods=["GET", "POST"], skip_paths=["/open"])

    def preflight(path):
        return {
            "type": "http",
            "method": "OPTIONS",
            "path": path,
            "headers": [(b"origin", b"https://ok.test"), (b"access-control-request-method", b"GET")],
        }

    skipped = _drive(mw, preflight("/open"))
    assert called == ["/open"]
    assert skipped[0]["status"] == 200 and skipped[0]["headers"] == [(b"x-app", b"1")]

    active = _drive(mw, preflight("/api"))
    assert called == ["/open"]
    assert active[0]["status"] == 204
    assert (b"access-control-allow-origin", b"https://ok.test") in active[0]["headers"]
    assert (b"access-control-allow-methods", b"GET, POST") in active[0]["headers"]

    simple_skipped = _drive(mw, {"type": "http", "method": "GET", "path": "/open", "headers": [(b"origin", b"https://ok.test")]})
    assert simple_skipped[0]["headers"] == [(b"x-app", b"1")]
    simple_active = _drive(mw, {"type": "http", "method": "GET", "path": "/api", "headers": [(b"origin", b"https://ok.test")]})
    assert (b"vary", b"Origin") in simple_active[0]["headers"]


def test_gzip_skipped_path_is_not_compressed_nor_bounded():
    from edgeflow import GZipMiddleware

    def app_for(size):
        async def app(scope, receive, send):
            await send({"type": "http.response.start", "status": 200, "headers": [(b"content-length", str(size).encode())]})
            await send({"type": "http.response.body", "body": b"y" * size})

        return app

    scope = {"type": "http", "method": "GET", "headers": [(b"accept-encoding", b"gzip")]}
    for size in (2000, 5000):
        mw = GZipMiddleware(app_for(size), minimum_size=100, maximum_size=2500, skip_paths=["/raw"])
        skipped = _drive(mw, dict(scope, path="/raw"))
        assert skipped[1]["body"] == b"y" * size
        assert skipped[0]["headers"] == [(b"content-length", str(size).encode())]
    mw = GZipMiddleware(app_for(2000), minimum_size=100, maximum_size=2500, skip_paths=["/raw"])
    active = _drive(mw, dict(scope, path="/api"))
    assert gzip.decompress(active[1]["body"]) == b"y" * 2000
    mw = GZipMiddleware(app_for(5000), minimum_size=100, maximum_size=2500, skip_paths=["/raw"])
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    with pytest.raises(ValueError):
        asyncio.run(mw(dict(scope, path="/api"), receive, send))
    assert sent == []


def test_body_limit_skipped_path_enforces_neither_declared_nor_streamed_size():
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    got = []

    async def app(scope, receive, send):
        while True:
            message = await receive()
            got.append(message.get("body", b""))
            if not message.get("more_body", False):
                return

    def receive_factory():
        chunks = [{"type": "http.request", "body": b"123456", "more_body": True}, {"type": "http.request", "body": b"789", "more_body": False}]

        async def receive():
            return chunks.pop(0)

        return receive

    mw = BodyLimitMiddleware(app, 5, skip_paths=["/upload"])
    for declared in (b"100", None):
        headers = [(b"content-length", declared)] if declared else []
        asyncio.run(mw({"type": "http", "path": "/upload", "headers": headers}, receive_factory(), None))
    assert got == [b"123456", b"789", b"123456", b"789"]

    got.clear()
    with pytest.raises(BodyTooLarge) as excinfo:
        asyncio.run(mw({"type": "http", "path": "/other", "headers": []}, receive_factory(), None))
    assert excinfo.value.limit == 5
    assert got == []
    with pytest.raises(BodyTooLarge):
        asyncio.run(mw({"type": "http", "path": "/other", "headers": [(b"content-length", b"100")]}, receive_factory(), None))
    assert got == []


def test_exception_skipped_path_propagates_everything_and_active_path_converts():
    from edgeflow import BodyTooLarge, ExceptionMiddleware

    def make(exc):
        async def app(scope, receive, send):
            raise exc

        return app

    handlers = {KeyError: lambda exc: (418, b"teapot")}
    for exc in (ValueError("v"), BodyTooLarge(3), KeyError("k")):
        mw = ExceptionMiddleware(make(exc), handlers=handlers, skip_paths=["/raw"])
        sent = []

        async def send(message):
            sent.append(message)

        async def receive():
            return {"type": "http.request"}

        with pytest.raises(type(exc)):
            asyncio.run(mw({"type": "http", "path": "/raw", "headers": []}, receive, send))
        assert sent == []

    expected = {ValueError: (400, b"bad request"), BodyTooLarge: (413, b"request body too large"), KeyError: (418, b"teapot")}
    for exc in (ValueError("v"), BodyTooLarge(3), KeyError("k")):
        mw = ExceptionMiddleware(make(exc), handlers=handlers, skip_paths=["/raw"])
        sent = _drive(mw, {"type": "http", "path": "/api", "headers": []})
        status, body = expected[type(exc)]
        assert sent[0]["status"] == status and sent[1]["body"] == body


def test_stacked_middlewares_each_honor_their_own_skip_paths():
    from edgeflow import BodyLimitMiddleware, BodyTooLarge, ExceptionMiddleware, GZipMiddleware, HeadersMiddleware

    async def app(scope, receive, send):
        await receive()
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"z" * 600})

    stack = ExceptionMiddleware(
        BodyLimitMiddleware(
            HeadersMiddleware(GZipMiddleware(app, minimum_size=100, skip_paths=["/b"]), additions=[("x-h", "1")], skip_paths=["/c"]),
            10,
            skip_paths=["/a"],
        ),
        skip_paths=["/d"],
    )

    def scope(path):
        return {
            "type": "http",
            "path": path,
            "headers": [(b"accept-encoding", b"gzip"), (b"content-length", b"50")],
        }

    big = {"type": "http.request", "body": b"q" * 50, "more_body": False}

    async def receive():
        return big

    def run(path):
        sent = []

        async def send(message):
            sent.append(message)

        asyncio.run(stack(scope(path), receive, send))
        return sent

    # /a skips the body limit only: the response is compressed and shaped.
    a = run("/a")
    assert (b"content-encoding", b"gzip") in a[0]["headers"] and (b"x-h", b"1") in a[0]["headers"]
    # /b skips gzip only, but the declared body is over the limit -> 413.
    b = run("/b")
    assert b[0]["status"] == 413 and b[1]["body"] == b"request body too large"
    # /d skips error conversion only: the oversize body error propagates.
    with pytest.raises(BodyTooLarge):
        run("/d")
