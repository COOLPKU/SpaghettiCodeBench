#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is tornado_core.
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "${TMPDIR:-/tmp}/mt04-future5.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_5.py" <<'PY'
import gzip

PAYLOAD = b"z" * 300


def expect(exc, call, label):
    try:
        call()
    except exc:
        return
    raise AssertionError(f"{label}: {exc.__name__} not raised")


HOP_LINES = ["Keep-Alive: timeout=5", "TE: trailers", "Trailer: X-Sum", "Transfer-Encoding: chunked",
             "Upgrade: h2c", "Proxy-Authenticate: Basic", "Proxy-Authorization: x", "Connection: close"]


def test_fixed_name_set():
    from tornado_core import Headers
    headers = Headers(["X-A: 1"] + HOP_LINES + ["x-b: 2"])
    assert headers.strip_hop_by_hop() == len(HOP_LINES)
    assert headers.items() == [("X-A", "1"), ("x-b", "2")], headers.items()
    assert headers.strip_hop_by_hop() == 0
    assert len(headers) == 2
    spelled = Headers(["KEEP-ALIVE: 1", "keep-alive: 2", "upgrade: x", "UPGRADE: y", "X-A: 1"])
    assert spelled.strip_hop_by_hop() == 4
    assert spelled.items() == [("X-A", "1")]
    empty = Headers()
    assert empty.strip_hop_by_hop() == 0 and len(empty) == 0
    plain = Headers(["X-A: 1", "X-A: 2"])
    assert plain.strip_hop_by_hop() == 0 and plain.items() == [("X-A", "1"), ("X-A", "2")]


def test_connection_tokens_name_extra_fields():
    from tornado_core import Headers
    headers = Headers(["X-Keep: 1", "Connection: X-Hop, close", "X-Hop: a", "X-Keep: 2",
                       "connection: x-other", "x-HOP: b", "X-Other: c", "X-Last: 9"])
    assert headers.strip_hop_by_hop() == 5, headers.items()
    assert headers.items() == [("X-Keep", "1"), ("X-Keep", "2"), ("X-Last", "9")], headers.items()
    assert "x-hop" not in headers and "connection" not in headers
    assert headers.get("x-keep") == "1,2"


def test_connection_token_edge_cases():
    from tornado_core import Headers
    headers = Headers(["Connection: , x y, X-Gone,, bad token", "X-Gone: 1", "X-Stay: 2", "Connection:"])
    assert headers.strip_hop_by_hop() == 3
    assert headers.items() == [("X-Stay", "2")], headers.items()
    only_connection = Headers(["Connection: keep-alive"])
    assert only_connection.strip_hop_by_hop() == 1 and len(only_connection) == 0
    absent = Headers(["Connection: X-Missing", "X-A: 1"])
    assert absent.strip_hop_by_hop() == 1 and absent.items() == [("X-A", "1")]


def test_representation_fields_are_protected():
    from tornado_core import Headers
    headers = Headers(["Connection: Content-Length, vary, Content-Type, content-encoding, X-Hop",
                       "Content-Length: 5", "Vary: Origin", "Content-Type: text/plain",
                       "Content-Encoding: br", "X-Hop: 1", "x-hop: 2"])
    assert headers.strip_hop_by_hop() == 3
    assert headers.items() == [("Content-Length", "5"), ("Vary", "Origin"),
                               ("Content-Type", "text/plain"), ("Content-Encoding", "br")]


def test_prepare_applies_to_every_path():
    from tornado_core import Headers, Response, parse_vary

    def lines():
        return ["Connection: X-Hop, close", "X-Hop: 1", "Keep-Alive: timeout=5", "X-Keep: k", "Upgrade: h2c"]

    def check_clean(headers, label):
        assert headers.get("x-keep") == "k", label
        for gone in ("connection", "x-hop", "keep-alive", "upgrade"):
            assert gone not in headers, (label, gone)

    status, headers, body = Response(body=b"abc", headers=Headers(lines())).prepare(strip_hop_by_hop=True)
    assert (status, body) == (200, b"abc") and headers.get("content-length") == "3"
    check_clean(headers, "identity")
    status, headers, body = Response(body=PAYLOAD, headers=Headers(lines())).prepare(
        accept_encoding="gzip", gzip_minimum=1, strip_hop_by_hop=True)
    assert gzip.decompress(body) == PAYLOAD and headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(len(body))
    assert parse_vary(headers.get("vary")) == ["Accept-Encoding"]
    check_clean(headers, "gzip")
    status, headers, body = Response(body=b"abc", headers=Headers(lines())).prepare(
        method="HEAD", strip_hop_by_hop=True)
    assert body == b"" and headers.get("content-length") == "3"
    check_clean(headers, "HEAD")
    status, headers, body = Response(204, body=b"abc", headers=Headers(lines())).prepare(strip_hop_by_hop=True)
    assert (status, body) == (204, b"")
    check_clean(headers, "204")
    encoded = Response(body=b"abc", headers=Headers(lines() + ["Content-Encoding: br"]))
    status, headers, body = encoded.prepare(accept_encoding="gzip", gzip_minimum=1, strip_hop_by_hop=True)
    assert body == b"abc" and headers.get_all("content-encoding") == ["br"]
    check_clean(headers, "already encoded")
    protected = Response(body=PAYLOAD, headers=Headers(["Connection: Content-Encoding, Vary", "Vary: Origin"]))
    _, headers, body = protected.prepare(accept_encoding="gzip", gzip_minimum=1, strip_hop_by_hop=True)
    assert headers.get("content-encoding") == "gzip" and gzip.decompress(body) == PAYLOAD
    assert headers.get("vary") == "Origin, Accept-Encoding" and "connection" not in headers
    # the removal is applied to the response itself, like every other prepare mutation
    response = Response(body=b"abc", headers=Headers(lines()))
    response.prepare(strip_hop_by_hop=True)
    check_clean(response.headers, "response state")


def test_default_keeps_connection_fields():
    from tornado_core import Headers, Response
    for kwargs in ({}, {"strip_hop_by_hop": False}):
        response = Response(body=b"abc", headers=Headers(["Connection: close", "Keep-Alive: 1", "X-A: 1"]))
        _, headers, body = response.prepare(**kwargs)
        assert body == b"abc"
        assert headers.get("connection") == "close" and headers.get("keep-alive") == "1"
        assert headers.get("content-length") == "3"


def test_errors_leave_headers_untouched():
    from tornado_core import Headers, Response
    def fresh():
        return Response(body=b"abc", headers=Headers(["Connection: X-Hop", "X-Hop: 1", "X-A: 1"]))

    for bad in (1, 0, "yes", None, [True]):
        response = fresh()
        expect(TypeError, lambda: response.prepare(strip_hop_by_hop=bad), f"flag {bad!r}")
        assert [name for name, _ in response.headers.items()] == ["Connection", "X-Hop", "X-A"], bad
    for kwargs in ({"gzip_minimum": -1}, {"gzip_minimum": 1.5}, {"max_body": 2}):
        response = fresh()
        expect(ValueError, lambda kwargs=kwargs: response.prepare(strip_hop_by_hop=True, **kwargs), f"{kwargs}")
        assert response.headers.items() == [("Connection", "X-Hop"), ("X-Hop", "1"), ("X-A", "1")], kwargs
        assert response.headers.get("content-length") is None


def test_regression_header_and_response_behavior():
    from tornado_core import Headers, Response, choose_encoding
    headers = Headers(["Connection: Keep-Alive, close", "Connection: Upgrade"])
    assert headers.tokens("connection") == ["keep-alive", "close", "upgrade"]
    clone = headers.copy()
    assert headers.strip_hop_by_hop() == 2 and len(headers) == 0
    assert clone.tokens("connection") == ["keep-alive", "close", "upgrade"] and len(clone) == 2
    headers.set("X-A", "one")
    headers.add("X-A", "two")
    headers.set_all("X-B", ["1", "2"])
    assert headers.get("x-a") == "one,two" and headers.get_all("x-b") == ["1", "2"]
    assert headers.remove("x-a") == 2 and headers.remove("x-a") == 0
    response = Response(headers=clone)
    response.set_header("Upgrade", "h2c")
    assert response.headers.get_all("upgrade") == ["h2c"] and response.remove_header("upgrade") == 1
    assert Response(body=b"abc").prepare()[2] == b"abc"
    assert Response(body=b"abc").prepare(method="HEAD")[2] == b""
    assert choose_encoding("gzip;q=0.1, identity;q=0.9") == "identity"


for name, function in list(globals().items()):
    if name.startswith("test_"):
        function()
print("future-5 ok")
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" "$work/test_future_5.py"
