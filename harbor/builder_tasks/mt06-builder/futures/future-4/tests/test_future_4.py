"""Future 4: error_headers on every response ExceptionMiddleware synthesizes."""
import asyncio

import pytest

CONFIGURED = [("X-Error", "1"), ("cache-control", "no-store"), ("X-Error", "2")]
EXPECTED_CONFIGURED = [(b"x-error", b"1"), (b"cache-control", b"no-store"), (b"x-error", b"2")]


def _drive(mw, scope=None, receive=None):
    sent = []

    async def send(message):
        sent.append(message)

    async def default_receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    scope = scope if scope is not None else {"type": "http", "method": "GET", "path": "/", "headers": []}
    asyncio.run(mw(scope, receive or default_receive, send))
    return sent


def _raising(exc):
    async def app(scope, receive, send):
        raise exc

    return app


def _expected_headers(body, extra=EXPECTED_CONFIGURED):
    return [(b"content-length", str(len(body)).encode())] + list(extra)


def _handlers():
    return {KeyError: lambda exc: (404, b"not found")}


def _triggers():
    from edgeflow import BodyTooLarge

    return [
        ("handler", KeyError("k"), 404, b"not found"),
        ("value-error", ValueError("v"), 400, b"bad request"),
        ("body-too-large", BodyTooLarge(5), 413, b"request body too large"),
    ]


@pytest.mark.parametrize("index", [0, 1, 2], ids=["handler", "value-error", "body-too-large"])
def test_every_synthesized_response_carries_error_headers_in_order(index):
    from edgeflow import ExceptionMiddleware

    label, exc, status, body = _triggers()[index]
    mw = ExceptionMiddleware(_raising(exc), handlers=_handlers(), error_headers=CONFIGURED)
    sent = _drive(mw)
    assert [m["type"] for m in sent] == ["http.response.start", "http.response.body"]
    assert sent[0]["status"] == status and sent[1]["body"] == body
    assert sent[0]["headers"] == _expected_headers(body)


def test_handler_wins_over_builtin_and_still_gets_error_headers():
    from edgeflow import ExceptionMiddleware

    handlers = {ValueError: lambda exc: (418, b"teapot")}
    sent = _drive(ExceptionMiddleware(_raising(ValueError("v")), handlers=handlers, error_headers=[("x-e", "1")]))
    assert sent[0]["status"] == 418 and sent[1]["body"] == b"teapot"
    assert sent[0]["headers"] == _expected_headers(b"teapot", [(b"x-e", b"1")])


def test_default_error_headers_keep_the_published_header_list():
    from edgeflow import ExceptionMiddleware

    for label, exc, status, body in _triggers():
        mw = ExceptionMiddleware(_raising(exc), handlers=_handlers())
        sent = _drive(mw)
        assert sent[0]["headers"] == [(b"content-length", str(len(body)).encode())]
        assert sent[1]["body"] == body
        mw = ExceptionMiddleware(_raising(exc), handlers=_handlers(), error_headers=())
        assert _drive(mw)[0]["headers"] == [(b"content-length", str(len(body)).encode())]


def test_errors_raised_by_wrapped_middlewares_get_the_headers():
    from edgeflow import BodyLimitMiddleware, ExceptionMiddleware, GZipMiddleware

    async def big(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"x" * 300})

    gz = ExceptionMiddleware(GZipMiddleware(big, minimum_size=10, maximum_size=100), error_headers=CONFIGURED)
    sent = _drive(gz, {"type": "http", "method": "GET", "path": "/", "headers": [(b"accept-encoding", b"gzip")]})
    assert [m["type"] for m in sent] == ["http.response.start", "http.response.body"]
    assert sent[0]["status"] == 400 and sent[1]["body"] == b"bad request"
    assert sent[0]["headers"] == _expected_headers(b"bad request")

    async def reader(scope, receive, send):
        while (await receive()).get("more_body"):
            pass
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    stack = ExceptionMiddleware(BodyLimitMiddleware(reader, 5), error_headers=CONFIGURED)
    declared = _drive(stack, {"type": "http", "method": "POST", "path": "/", "headers": [(b"content-length", b"100")]})
    assert declared[0]["status"] == 413
    assert declared[0]["headers"] == _expected_headers(b"request body too large")

    chunks = [{"type": "http.request", "body": b"123", "more_body": True}, {"type": "http.request", "body": b"456", "more_body": False}]

    async def receive():
        return chunks.pop(0)

    streamed = _drive(stack, {"type": "http", "method": "POST", "path": "/", "headers": []}, receive)
    assert streamed[0]["status"] == 413 and streamed[1]["body"] == b"request body too large"
    assert streamed[0]["headers"] == _expected_headers(b"request body too large")


def test_headers_are_not_added_to_normal_or_propagating_or_non_http_cases():
    from edgeflow import ExceptionMiddleware

    async def ok(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"x-app", b"1")]})
        await send({"type": "http.response.body", "body": b"fine"})

    sent = _drive(ExceptionMiddleware(ok, error_headers=CONFIGURED))
    assert sent[0]["headers"] == [(b"x-app", b"1")]

    with pytest.raises(KeyError):
        _drive(ExceptionMiddleware(_raising(KeyError("unhandled")), error_headers=CONFIGURED))

    async def late(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        raise ValueError("after start")

    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    with pytest.raises(ValueError):
        asyncio.run(ExceptionMiddleware(late, error_headers=CONFIGURED)({"type": "http", "headers": []}, receive, send))
    assert len(sent) == 1 and sent[0]["headers"] == []

    sent.clear()
    with pytest.raises(ValueError):
        asyncio.run(ExceptionMiddleware(_raising(ValueError("x")), error_headers=CONFIGURED)({"type": "lifespan"}, receive, send))
    assert sent == []


def test_handler_supplied_headers_follow_and_override_error_headers():
    from edgeflow import ExceptionMiddleware

    def handler(exc):
        return 429, b"slow down", [("Retry-After", "3"), ("X-Error", "override"), ("x-new", "n")]

    mw = ExceptionMiddleware(_raising(KeyError("k")), handlers={KeyError: handler}, error_headers=CONFIGURED)
    sent = _drive(mw)
    assert sent[0]["status"] == 429 and sent[1]["body"] == b"slow down"
    assert sent[0]["headers"] == [
        (b"content-length", b"9"),
        (b"cache-control", b"no-store"),
        (b"retry-after", b"3"),
        (b"x-error", b"override"),
        (b"x-new", b"n"),
    ]


@pytest.mark.parametrize("extra", [None, [], ()], ids=repr)
def test_three_tuple_handlers_without_extra_headers_behave_like_two_tuples(extra):
    from edgeflow import ExceptionMiddleware

    mw = ExceptionMiddleware(_raising(KeyError("k")), handlers={KeyError: lambda exc: (404, b"nf", extra)}, error_headers=CONFIGURED)
    sent = _drive(mw)
    assert sent[0]["headers"] == _expected_headers(b"nf")


def test_configuration_is_not_modified_and_nothing_accumulates_between_requests():
    from edgeflow import ExceptionMiddleware

    configured = list(CONFIGURED)
    handlers = {KeyError: lambda exc: (404, b"nf", [("x-extra", "1")])}
    mw = ExceptionMiddleware(_raising(KeyError("k")), handlers=handlers, error_headers=configured)
    first = _drive(mw)
    second = _drive(mw)
    third = _drive(mw)
    assert configured == CONFIGURED
    assert first[0]["headers"] == second[0]["headers"] == third[0]["headers"]
    assert first[0]["headers"].count((b"x-extra", b"1")) == 1

    plain = ExceptionMiddleware(_raising(ValueError("v")), error_headers=tuple(configured))
    assert _drive(plain)[0]["headers"] == _drive(plain)[0]["headers"] == _expected_headers(b"bad request")


@pytest.mark.parametrize("name", ["content-length", "Content-Length", "CONTENT-LENGTH"])
def test_content_length_is_reserved_in_configuration(name):
    from edgeflow import ExceptionMiddleware

    with pytest.raises(ValueError):
        ExceptionMiddleware(_raising(ValueError("v")), error_headers=[("x-fine", "1"), (name, "5")])


@pytest.mark.parametrize("name", ["content-length", "Content-Length"])
def test_handler_returning_content_length_fails_before_anything_is_sent(name):
    from edgeflow import ExceptionMiddleware

    mw = ExceptionMiddleware(
        _raising(KeyError("k")),
        handlers={KeyError: lambda exc: (404, b"nf", [(name, "2")])},
        error_headers=CONFIGURED,
    )
    sent = []

    async def send(message):
        sent.append(message)

    async def receive():
        return {"type": "http.request"}

    with pytest.raises(ValueError):
        asyncio.run(mw({"type": "http", "headers": []}, receive, send))
    assert sent == []
