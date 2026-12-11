#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is tornado_core.
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "${TMPDIR:-/tmp}/mt04-future1.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_1.py" <<'PY'
import gzip


def expect(exc, call, label):
    try:
        call()
    except exc:
        return
    raise AssertionError(f"{label}: {exc.__name__} not raised")


def full():
    from tornado_core import Headers
    return Headers(["A: 1", "B: 2"], max_fields=2)


AB = [("A", "1"), ("B", "2")]


def test_constructor_limit():
    from tornado_core import Headers
    assert Headers(["A: 1", "B: 2"], max_fields=2).items() == AB
    assert len(Headers([], max_fields=0)) == 0
    expect(ValueError, lambda: Headers(["A: 1", "B: 2", "C: 3"], max_fields=2), "three lines, limit two")
    expect(ValueError, lambda: Headers(["A: 1"], max_fields=0), "one line, limit zero")
    unbounded = Headers(["F%d: v" % i for i in range(120)])
    assert len(unbounded) == 120
    assert len(Headers(["F%d: v" % i for i in range(120)], max_fields=None)) == 120
    expect(ValueError, lambda: Headers(["A: 1", "broken"], max_fields=5), "invalid line still rejected")


def test_limit_value_validation():
    from tornado_core import Headers
    for bad in (-1, 1.5, True, "3"):
        expect(ValueError, lambda bad=bad: Headers(["A: 1"], max_fields=bad), f"max_fields={bad!r}")
    assert len(Headers(max_fields=7)) == 0


def test_mutators_on_a_full_collection():
    # (label, mutation, fits, expected items when it fits)
    cases = [
        ("add new name", lambda h: h.add("C", "3"), False, None),
        ("add duplicate name", lambda h: h.add("a", "x"), False, None),
        ("set new name", lambda h: h.set("C", "3"), False, None),
        ("set existing name", lambda h: h.set("a", "9"), True, [("a", "9"), ("B", "2")]),
        ("set_all grows", lambda h: h.set_all("A", ["1", "2"]), False, None),
        ("set_all same size", lambda h: h.set_all("B", ["x"]), True, [("A", "1"), ("B", "x")]),
        ("set_all shrinks", lambda h: h.set_all("A", []), True, [("B", "2")]),
        ("set_all new name", lambda h: h.set_all("C", ["3"]), False, None),
        ("set_all absent empty", lambda h: h.set_all("C", []), True, AB),
    ]
    for label, mutate, fits, expected in cases:
        headers = full()
        if fits:
            mutate(headers)
            assert headers.items() == expected, (label, headers.items())
        else:
            expect(ValueError, lambda: mutate(headers), label)
            assert headers.items() == AB, (label, headers.items())
            assert len(headers) == 2
    from tornado_core import Headers
    headers = Headers(["A: 1", "B: 2", "A: 3"], max_fields=3)
    headers.set("a", "z")
    assert headers.items() == [("a", "z"), ("B", "2")]
    headers.add("C", "3")
    assert len(headers) == 3
    expect(ValueError, lambda: headers.set_all("A", ["1", "2"]), "set_all grows past the limit")
    assert headers.items() == [("a", "z"), ("B", "2"), ("C", "3")], headers.items()
    headers.set_all("A", ["1"])
    assert headers.get_all("a") == ["1"] and len(headers) == 3


def test_invalid_input_is_still_rejected_without_change():
    for mutate in (lambda h: h.add("bad name", "v"), lambda h: h.add("A", "a\x00b"),
                   lambda h: h.set("A", "a\r\nb"), lambda h: h.set_all("A", ["ok", "bad\x00"])):
        headers = full()
        expect(ValueError, lambda: mutate(headers), "invalid input")
        assert headers.items() == AB


def test_capacity_is_released_by_remove_and_clear():
    headers = full()
    assert headers.remove("a") == 1
    headers.add("C", "3")
    assert headers.items() == [("B", "2"), ("C", "3")]
    expect(ValueError, lambda: headers.add("D", "4"), "full again")
    headers.clear()
    headers.add("X", "1")
    headers.add("Y", "2")
    expect(ValueError, lambda: headers.add("Z", "3"), "full after clear")
    assert headers.items() == [("X", "1"), ("Y", "2")]


def test_copy_keeps_the_limit_and_is_independent():
    from tornado_core import Headers
    original = Headers(["A: 1"], max_fields=2)
    clone = original.copy()
    clone.add("B", "2")
    assert original.items() == [("A", "1")]
    expect(ValueError, lambda: clone.add("C", "3"), "clone limit")
    original.add("B", "2")
    expect(ValueError, lambda: original.add("C", "3"), "original limit")
    assert full().copy().items() == AB
    expect(ValueError, lambda: full().copy().add("C", "3"), "copy of a full collection")
    free = Headers(["A: 1"]).copy()
    for index in range(5):
        free.add("F%d" % index, "v")
    assert len(free) == 6


def test_response_header_helpers():
    from tornado_core import Response
    response = Response(headers=full())
    expect(ValueError, lambda: response.set_header("C", "3"), "set_header new")
    expect(ValueError, lambda: response.add_header("A", "x"), "add_header")
    expect(ValueError, lambda: response.set_content_type("text/plain"), "set_content_type new")
    assert response.headers.items() == AB
    response.set_header("a", "9")
    assert response.headers.items() == [("a", "9"), ("B", "2")]
    assert response.remove_header("B") == 1
    response.set_content_type("text/plain")
    assert response.headers.get("content-type") == "text/plain"
    expect(ValueError, lambda: response.add_header("D", "4"), "add_header on full")
    expect(ValueError, lambda: response.set_content_type("a\r\nb"), "injection stays ValueError")
    assert len(response.headers) == 2


def test_prepare_respects_the_limit_atomically():
    from tornado_core import Headers, Response, parse_vary
    payload = b"x" * 300
    # identity path adds Content-Length only
    response = Response(body=b"abc", headers=Headers(max_fields=0))
    expect(ValueError, lambda: response.prepare(), "no room for Content-Length")
    assert response.headers.items() == [] and response.body == b"abc"
    status, headers, body = Response(body=b"abc", headers=Headers(max_fields=1)).prepare()
    assert (status, body) == (200, b"abc") and headers.get("content-length") == "3"
    # gzip path needs Content-Encoding, Vary and Content-Length
    response = Response(body=payload, headers=Headers(max_fields=2))
    expect(ValueError, lambda: response.prepare(accept_encoding="gzip", gzip_minimum=1), "gzip needs three")
    assert response.headers.items() == [], response.headers.items()
    response = Response(body=payload, headers=Headers(["X-A: 1"], max_fields=3))
    expect(ValueError, lambda: response.prepare(accept_encoding="gzip", gzip_minimum=1), "gzip needs four")
    assert response.headers.items() == [("X-A", "1")], response.headers.items()
    status, headers, body = Response(body=payload, headers=Headers(max_fields=3)).prepare(
        accept_encoding="gzip", gzip_minimum=1)
    assert len(headers) == 3 and gzip.decompress(body) == payload
    assert headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(len(body))
    assert "Accept-Encoding" in parse_vary(headers.get("vary", ""))
    # replaced fields do not count as new ones
    stale = Headers(["Content-Length: 1", "Vary: Origin"], max_fields=3)
    _, headers, body = Response(body=payload, headers=stale).prepare(accept_encoding="gzip", gzip_minimum=1)
    assert len(headers) == 3 and headers.get("vary") == "Origin, Accept-Encoding"
    assert headers.get("content-length") == str(len(body))
    # HEAD, bodyless statuses and already encoded payloads still record Content-Length
    response = Response(body=b"abc", headers=Headers(max_fields=0))
    expect(ValueError, lambda: response.prepare(method="HEAD"), "HEAD needs Content-Length")
    expect(ValueError, lambda: Response(204, body=b"abc", headers=Headers(max_fields=0)).prepare(), "204")
    encoded = Response(body=b"abc", headers=Headers(["Content-Encoding: br"], max_fields=1))
    expect(ValueError, lambda: encoded.prepare(accept_encoding="gzip", gzip_minimum=1), "encoded needs Content-Length")
    assert encoded.headers.items() == [("Content-Encoding", "br")]
    encoded = Response(body=b"abc", headers=Headers(["Content-Encoding: br"], max_fields=2))
    _, headers, body = encoded.prepare(accept_encoding="gzip", gzip_minimum=1)
    assert body == b"abc" and headers.get("content-encoding") == "br" and len(headers) == 2


def test_prepare_bound_errors_still_win():
    from tornado_core import Headers, Response
    response = Response(body=b"abc", headers=Headers(["X-A: 1"], max_fields=5))
    expect(ValueError, lambda: response.prepare(gzip_minimum=-1), "gzip_minimum")
    expect(ValueError, lambda: response.prepare(max_body=2), "max_body")
    assert response.headers.items() == [("X-A", "1")]


def test_regression_without_limit():
    from tornado_core import Headers, Response, choose_encoding, parse_vary
    headers = Headers(["A: 1", "B: 2", "A: 3"])
    headers.set("a", "z")
    assert headers.items() == [("a", "z"), ("B", "2")]
    headers.set_all("B", ["1", "2"])
    assert headers.get("b") == "1,2" and headers.tokens("b") == ["1", "2"] and "b" in headers
    payload = b"y" * 300
    _, out, body = Response(body=payload).prepare(accept_encoding="gzip", gzip_minimum=1)
    assert gzip.decompress(body) == payload and out.get("content-encoding") == "gzip"
    assert "Accept-Encoding" in parse_vary(out.get("vary", ""))
    assert Response(204, body=b"abc").prepare()[2] == b""
    assert choose_encoding("gzip;q=0.1, identity;q=0.9") == "identity"


for name, function in list(globals().items()):
    if name.startswith("test_"):
        function()
print("future-1 ok")
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" "$work/test_future_1.py"
