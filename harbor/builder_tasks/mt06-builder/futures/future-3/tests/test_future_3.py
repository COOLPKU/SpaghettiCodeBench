"""Future 3: incoming request headers are read case-insensitively and repeat-aware."""
import asyncio
import gzip

import pytest

ORIGIN = b"https://ok.test"
CASINGS = [lambda n: n, lambda n: n.upper(), lambda n: n.title(), lambda n: n.swapcase()]
CASING_IDS = ["lower", "upper", "title", "swapcase"]


def _drive(mw, scope, receive=None):
    sent = []

    async def send(message):
        sent.append(message)

    async def default_receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    asyncio.run(mw(scope, receive or default_receive, send))
    return sent


async def _app(scope, receive, send):
    await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
    await send({"type": "http.response.body", "body": b"ok"})


def _cors(**kw):
    from edgeflow import CORSMiddleware

    options = dict(origins=["https://ok.test"], methods=["GET", "POST"], headers=["X-Token", "x-other"], max_age=60)
    options.update(kw)
    return CORSMiddleware(_app, **options)


def _simple(headers):
    return {"type": "http", "method": "GET", "headers": headers}


def _preflight(headers):
    return {"type": "http", "method": "OPTIONS", "headers": headers}


def _names(message):
    return [name for name, value in message["headers"]]


def _for_all(argname, values):
    """Run one test body over every value (one test id, so a single bad case fails the whole test)."""

    def decorate(fn):
        def runner():
            for value in values:
                fn(**{argname: value})

        runner.__name__ = fn.__name__
        return runner

    return decorate


# ---- case-insensitive names ------------------------------------------------


@pytest.mark.parametrize("casing", CASINGS, ids=CASING_IDS)
def test_cors_simple_request_reads_origin_in_any_case(casing):
    sent = _drive(_cors(), _simple([(casing(b"origin"), ORIGIN)]))
    assert (b"access-control-allow-origin", ORIGIN) in sent[0]["headers"]
    assert (b"vary", b"Origin") in sent[0]["headers"]
    assert (b"content-type", b"text/plain") in sent[0]["headers"]
    unlisted = _drive(_cors(), _simple([(casing(b"origin"), b"https://bad.test")]))
    assert b"access-control-allow-origin" not in _names(unlisted[0])
    assert b"vary" not in _names(unlisted[0])


@pytest.mark.parametrize("casing", CASINGS, ids=CASING_IDS)
def test_cors_preflight_reads_all_three_headers_in_any_case(casing):
    headers = [
        (casing(b"origin"), ORIGIN),
        (casing(b"access-control-request-method"), b"post"),
        (casing(b"access-control-request-headers"), b"X-Token"),
    ]
    sent = _drive(_cors(), _preflight(headers))
    assert sent[0]["status"] == 204
    assert (b"access-control-allow-origin", ORIGIN) in sent[0]["headers"]
    assert (b"access-control-allow-methods", b"GET, POST") in sent[0]["headers"]
    assert (b"access-control-allow-headers", b"x-token, x-other") in sent[0]["headers"]
    assert (b"access-control-max-age", b"60") in sent[0]["headers"]
    assert sent[1]["body"] == b""

    rejected_method = [(casing(b"origin"), ORIGIN), (casing(b"access-control-request-method"), b"DELETE")]
    assert _drive(_cors(), _preflight(rejected_method))[0]["status"] == 400
    rejected_header = [
        (casing(b"origin"), ORIGIN),
        (casing(b"access-control-request-method"), b"GET"),
        (casing(b"access-control-request-headers"), b"x-unknown"),
    ]
    assert _drive(_cors(), _preflight(rejected_header))[0]["status"] == 400
    plain = [(casing(b"origin"), ORIGIN), (casing(b"access-control-request-method"), b"GET")]
    answered = _drive(_cors(), _preflight(plain))
    assert answered[0]["status"] == 204 and b"access-control-allow-headers" not in _names(answered[0])


def _gzip_run(headers, size=2000):
    from edgeflow import GZipMiddleware

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"text/plain")]})
        await send({"type": "http.response.body", "body": b"g" * size})

    return _drive(GZipMiddleware(app, minimum_size=100), _simple(headers))


@pytest.mark.parametrize("casing", CASINGS, ids=CASING_IDS)
def test_gzip_reads_accept_encoding_in_any_case(casing):
    sent = _gzip_run([(casing(b"accept-encoding"), b"deflate, GZip")])
    assert (b"content-encoding", b"gzip") in sent[0]["headers"]
    assert gzip.decompress(sent[1]["body"]) == b"g" * 2000
    plain = _gzip_run([(casing(b"accept-encoding"), b"identity")])
    assert b"content-encoding" not in _names(plain[0]) and plain[1]["body"] == b"g" * 2000


@pytest.mark.parametrize("casing", CASINGS, ids=CASING_IDS)
def test_body_limit_reads_content_length_in_any_case(casing):
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    called = []

    async def app(scope, receive, send):
        called.append(1)

    mw = BodyLimitMiddleware(app, 10)
    with pytest.raises(BodyTooLarge):
        _drive(mw, {"type": "http", "headers": [(casing(b"content-length"), b"100")]})
    assert called == []
    _drive(mw, {"type": "http", "headers": [(casing(b"content-length"), b"10")]})
    assert called == [1]


@pytest.mark.parametrize("casing", CASINGS, ids=CASING_IDS)
def test_request_additions_skip_names_already_present_in_any_case(casing):
    from edgeflow import HeadersMiddleware

    seen = []

    async def app(scope, receive, send):
        seen.append(list(scope["headers"]))

    mw = HeadersMiddleware(app, request_additions=[("X-Trace", "new"), ("x-other", "added")])
    original = {"type": "http", "method": "GET", "headers": [(casing(b"x-trace"), b"old")]}
    _drive(mw, original)
    assert seen[0] == [(casing(b"x-trace"), b"old"), (b"x-other", b"added")]
    assert original["headers"] == [(casing(b"x-trace"), b"old")]


# ---- repeated headers -------------------------------------------------------


@_for_all("lines", [[b"br", b"gzip"], [b"gzip", b"br"], [b"identity", b"deflate, gzip", b"br"]])
def test_gzip_considers_every_accept_encoding_line(lines):
    headers = [(b"accept-encoding" if i % 2 == 0 else b"Accept-Encoding", line) for i, line in enumerate(lines)]
    sent = _gzip_run(headers)
    assert (b"content-encoding", b"gzip") in sent[0]["headers"]
    assert gzip.decompress(sent[1]["body"]) == b"g" * 2000


@pytest.mark.parametrize("lines", [[b"br", b"deflate"], [b"identity", b"br, zstd"]], ids=repr)
def test_gzip_without_any_gzip_token_stays_uncompressed(lines):
    sent = _gzip_run([(b"accept-encoding", line) for line in lines])
    assert b"content-encoding" not in _names(sent[0]) and sent[1]["body"] == b"g" * 2000


@_for_all("values", [[b"3", b"100"], [b"100", b"3"], [b"abc", b"100"], [b"100", b"abc"], [b"3", b"4", b"11"]])
def test_body_limit_checks_every_content_length_line(values):
    from edgeflow import BodyLimitMiddleware, BodyTooLarge

    called = []

    async def app(scope, receive, send):
        called.append(1)

    headers = [(b"content-length" if i % 2 == 0 else b"Content-Length", value) for i, value in enumerate(values)]
    with pytest.raises(BodyTooLarge) as excinfo:
        _drive(BodyLimitMiddleware(app, 10), {"type": "http", "headers": headers})
    assert excinfo.value.limit == 10
    assert called == []


@pytest.mark.parametrize("values", [[b"3", b"10"], [b"abc", b"4"], [b"x", b"y"]], ids=repr)
def test_body_limit_allows_when_no_line_exceeds_the_limit(values):
    from edgeflow import BodyLimitMiddleware

    called = []

    async def app(scope, receive, send):
        called.append(1)

    headers = [(b"content-length", value) for value in values]
    _drive(BodyLimitMiddleware(app, 10), {"type": "http", "headers": headers})
    assert called == [1]


@pytest.mark.parametrize("lines", [[b"x-token", b"x-other"], [b"X-Other", b"x-token"], [b"x-token, x-other", b"X-TOKEN"]], ids=repr)
def test_preflight_accepts_when_every_requested_headers_line_is_configured(lines):
    headers = [(b"origin", ORIGIN), (b"access-control-request-method", b"GET")]
    headers += [(b"access-control-request-headers" if i % 2 == 0 else b"Access-Control-Request-Headers", line) for i, line in enumerate(lines)]
    sent = _drive(_cors(), _preflight(headers))
    assert sent[0]["status"] == 204
    assert (b"access-control-allow-headers", b"x-token, x-other") in sent[0]["headers"]


@_for_all("lines", [[b"x-token", b"x-unknown"], [b"x-unknown", b"x-token"], [b"", b"x-token", b"nope"]])
def test_preflight_rejects_when_any_requested_headers_line_is_unconfigured(lines):
    headers = [(b"origin", ORIGIN), (b"access-control-request-method", b"GET")]
    headers += [(b"access-control-request-headers", line) for line in lines]
    sent = _drive(_cors(), _preflight(headers))
    assert sent[0]["status"] == 400
    assert sent[1]["body"] == b""
    assert b"access-control-allow-origin" not in _names(sent[0])


@_for_all("origins", [[ORIGIN, ORIGIN], [ORIGIN, b"https://bad.test"], [b"https://bad.test", ORIGIN]])
def test_repeated_origin_is_treated_as_unlisted(origins):
    headers = [(b"origin" if i % 2 == 0 else b"ORIGIN", value) for i, value in enumerate(origins)]
    simple = _drive(_cors(), _simple(headers))
    assert b"access-control-allow-origin" not in _names(simple[0])
    assert b"vary" not in _names(simple[0])
    assert simple[0]["headers"] == [(b"content-type", b"text/plain")]
    assert simple[1]["body"] == b"ok"

    called = []

    async def app(scope, receive, send):
        called.append(1)

    from edgeflow import CORSMiddleware

    mw = CORSMiddleware(app, origins=["https://ok.test"], methods=["GET"])
    pre = _drive(mw, _preflight(headers + [(b"access-control-request-method", b"GET")]))
    assert pre[0]["status"] == 400 and pre[1]["body"] == b""
    assert b"access-control-allow-origin" not in _names(pre[0])
    assert called == []


@pytest.mark.parametrize("methods", [[b"GET", b"GET"], [b"GET", b"POST"], [b"get", b"Get"]], ids=repr)
def test_repeated_request_method_is_rejected_without_calling_the_app(methods):
    called = []

    async def app(scope, receive, send):
        called.append(1)

    from edgeflow import CORSMiddleware

    mw = CORSMiddleware(app, origins=["https://ok.test"], methods=["GET", "POST"])
    headers = [(b"origin", ORIGIN)] + [(b"access-control-request-method" if i == 0 else b"Access-Control-Request-Method", m) for i, m in enumerate(methods)]
    sent = _drive(mw, _preflight(headers))
    assert sent[0]["status"] == 400
    assert sent[1]["body"] == b""
    assert b"access-control-allow-methods" not in _names(sent[0])
    assert called == []


def test_repeated_non_cors_headers_do_not_change_published_cors_behavior():
    headers = [(b"origin", ORIGIN), (b"accept", b"a"), (b"accept", b"b"), (b"x-other", b"1")]
    sent = _drive(_cors(credentials=True), _simple(headers))
    assert (b"access-control-allow-origin", ORIGIN) in sent[0]["headers"]
    assert (b"access-control-allow-credentials", b"true") in sent[0]["headers"]
    assert (b"vary", b"Origin") in sent[0]["headers"]


def test_scope_and_header_list_are_not_mutated_by_any_reader():
    from edgeflow import BodyLimitMiddleware, GZipMiddleware, HeadersMiddleware

    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"z" * 600})

    headers = [(b"Accept-Encoding", b"br"), (b"ACCEPT-ENCODING", b"gzip"), (b"Content-Length", b"3"), (b"Origin", ORIGIN)]
    for build in (
        lambda: HeadersMiddleware(app, request_additions=[("x-trace", "1")]),
        lambda: GZipMiddleware(app, minimum_size=10),
        lambda: BodyLimitMiddleware(app, 10),
        lambda: _cors(),
    ):
        scope = {"type": "http", "method": "GET", "headers": list(headers)}
        before = dict(scope), list(scope["headers"])
        _drive(build(), scope)
        assert (dict(scope), scope["headers"]) == before
