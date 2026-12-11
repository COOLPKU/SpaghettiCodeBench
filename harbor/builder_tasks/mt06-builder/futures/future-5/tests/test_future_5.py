"""Future 5: a second http.response.start raises RuntimeError in every middleware."""
import asyncio
import gzip

import pytest

# name -> (builder(app), scope headers for the request)
KINDS = [
    "headers",
    "cors-allowed",
    "cors-unlisted",
    "gzip-client",
    "gzip-plain-client",
    "body-limit",
    "exception",
]


def _build(kind, app):
    import edgeflow

    if kind == "headers":
        return edgeflow.HeadersMiddleware(app, additions=[("x-added", "1")])
    if kind.startswith("cors"):
        return edgeflow.CORSMiddleware(app, origins=["https://ok.test"], credentials=True)
    if kind.startswith("gzip"):
        return edgeflow.GZipMiddleware(app, minimum_size=10)
    if kind == "body-limit":
        return edgeflow.BodyLimitMiddleware(app, 1000)
    return edgeflow.ExceptionMiddleware(app)


def _scope(kind):
    headers = []
    if kind == "cors-allowed":
        headers = [(b"origin", b"https://ok.test")]
    elif kind == "cors-unlisted":
        headers = [(b"origin", b"https://bad.test")]
    elif kind == "gzip-client":
        headers = [(b"accept-encoding", b"gzip")]
    elif kind == "gzip-plain-client":
        headers = [(b"accept-encoding", b"identity")]
    return {"type": "http", "method": "GET", "path": "/", "headers": headers}


def _run(mw, scope):
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    asyncio.run(mw(scope, receive, send))
    return sent


def _starts(sent):
    return [m for m in sent if m["type"] == "http.response.start"]


FIRST = {"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]}
SECOND = {"type": "http.response.start", "status": 500, "headers": [(b"x-second", b"1")]}
BODY = {"type": "http.response.body", "body": b"b" * 300}


@pytest.mark.parametrize("kind", KINDS)
def test_second_start_raises_runtime_error_in_the_app_and_is_not_forwarded(kind):
    outcomes = []

    async def app(scope, receive, send):
        await send(FIRST)
        try:
            await send(SECOND)
        except RuntimeError:
            outcomes.append("raised")
        await send(BODY)

    sent = _run(_build(kind, app), _scope(kind))
    assert outcomes == ["raised"]
    starts = _starts(sent)
    assert len(starts) == 1
    assert starts[0]["status"] == 200
    assert (b"x-second", b"1") not in starts[0]["headers"]
    assert sent[-1]["type"] == "http.response.body"


@pytest.mark.parametrize("kind", KINDS)
def test_uncaught_runtime_error_propagates_unchanged(kind):
    async def app(scope, receive, send):
        await send(FIRST)
        await send(SECOND)
        raise AssertionError("unreachable: the second start must raise")

    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    with pytest.raises(RuntimeError):
        asyncio.run(_build(kind, app)(_scope(kind), receive, send))
    assert len(_starts(sent)) <= 1
    assert not [m for m in sent if m["type"] == "http.response.start" and m["status"] == 500]


@pytest.mark.parametrize("kind", KINDS)
def test_third_start_also_raises(kind):
    outcomes = []

    async def app(scope, receive, send):
        await send(FIRST)
        for _ in range(2):
            try:
                await send(SECOND)
            except RuntimeError:
                outcomes.append("raised")
        await send(BODY)

    sent = _run(_build(kind, app), _scope(kind))
    assert outcomes == ["raised", "raised"]
    assert len(_starts(sent)) == 1


def test_first_response_completes_exactly_as_without_the_second_start():
    async def double(scope, receive, send):
        await send(FIRST)
        try:
            await send(SECOND)
        except RuntimeError:
            pass
        await send(BODY)

    async def single(scope, receive, send):
        await send(FIRST)
        await send(BODY)

    for kind in KINDS:
        assert _run(_build(kind, double), _scope(kind)) == _run(_build(kind, single), _scope(kind)), kind

    sent = _run(_build("gzip-client", double), _scope("gzip-client"))
    assert (b"content-encoding", b"gzip") in sent[0]["headers"]
    assert gzip.decompress(sent[1]["body"]) == b"b" * 300
    sent = _run(_build("headers", double), _scope("headers"))
    assert (b"x-added", b"1") in sent[0]["headers"]
    sent = _run(_build("cors-allowed", double), _scope("cors-allowed"))
    assert (b"access-control-allow-origin", b"https://ok.test") in sent[0]["headers"]
    assert (b"access-control-allow-credentials", b"true") in sent[0]["headers"]


@pytest.mark.parametrize("kind", KINDS)
def test_start_state_is_per_request_not_per_instance(kind):
    async def app(scope, receive, send):
        await send(FIRST)
        await send(BODY)

    mw = _build(kind, app)
    for _ in range(3):
        sent = _run(mw, _scope(kind))
        assert len(_starts(sent)) == 1

    async def concurrent():
        results = [[], []]

        async def receive():
            return {"type": "http.request", "body": b"", "more_body": False}

        def sender(index):
            async def send(message):
                results[index].append(message)
                await asyncio.sleep(0)

            return send

        async def slow(scope, receive, send):
            await send(FIRST)
            await asyncio.sleep(0)
            await send(BODY)

        mw = _build(kind, slow)
        await asyncio.gather(mw(_scope(kind), receive, sender(0)), mw(_scope(kind), receive, sender(1)))
        return results

    first, second = asyncio.run(concurrent())
    assert len(_starts(first)) == 1 and len(_starts(second)) == 1


def test_second_start_in_one_request_does_not_poison_the_next_request():
    calls = []

    async def app(scope, receive, send):
        calls.append(1)
        await send(FIRST)
        if len(calls) == 1:
            with pytest.raises(RuntimeError):
                await send(SECOND)
        await send(BODY)

    for kind in KINDS:
        calls.clear()
        mw = _build(kind, app)
        for _ in range(2):
            assert len(_starts(_run(mw, _scope(kind)))) == 1


def test_stacked_middlewares_pass_single_start_apps_and_guard_the_bottom_app():
    import edgeflow

    raised = []

    async def app(scope, receive, send):
        await send(FIRST)
        try:
            await send(SECOND)
        except RuntimeError:
            raised.append(1)
        await send(BODY)

    stack = edgeflow.ExceptionMiddleware(
        edgeflow.HeadersMiddleware(
            edgeflow.CORSMiddleware(
                edgeflow.GZipMiddleware(edgeflow.BodyLimitMiddleware(app, 1000), minimum_size=10),
                origins=["https://ok.test"],
            ),
            additions=[("x-added", "1")],
        )
    )
    scope = {"type": "http", "method": "GET", "headers": [(b"origin", b"https://ok.test"), (b"accept-encoding", b"gzip")]}
    sent = _run(stack, scope)
    assert raised == [1]
    assert len(_starts(sent)) == 1
    headers = sent[0]["headers"]
    assert (b"content-encoding", b"gzip") in headers
    assert (b"access-control-allow-origin", b"https://ok.test") in headers
    assert (b"x-added", b"1") in headers
    assert gzip.decompress(sent[1]["body"]) == b"b" * 300


def test_exception_middleware_still_propagates_after_start_and_converts_before():
    import edgeflow

    async def after_start(scope, receive, send):
        await send(FIRST)
        raise ValueError("late")

    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    with pytest.raises(ValueError):
        asyncio.run(edgeflow.ExceptionMiddleware(after_start)(_scope("exception"), receive, send))
    assert len(_starts(sent)) == 1

    async def before_start(scope, receive, send):
        raise ValueError("early")

    converted = _run(edgeflow.ExceptionMiddleware(before_start), _scope("exception"))
    assert converted[0]["status"] == 400 and converted[1]["body"] == b"bad request"


def test_cors_preflight_and_non_http_scopes_are_unaffected():
    import edgeflow

    called = []

    async def app(scope, receive, send):
        called.append(1)

    mw = edgeflow.CORSMiddleware(app, origins=["https://ok.test"])
    preflight = {
        "type": "http",
        "method": "OPTIONS",
        "headers": [(b"origin", b"https://ok.test"), (b"access-control-request-method", b"GET")],
    }
    sent = _run(mw, preflight)
    assert called == [] and sent[0]["status"] == 204 and len(_starts(sent)) == 1

    async def lifespan_app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.start", "status": 201, "headers": []})

    for kind in KINDS:
        sent = _run(_build(kind, lifespan_app), {"type": "lifespan"})
        assert [m["status"] for m in sent] == [200, 201], kind
