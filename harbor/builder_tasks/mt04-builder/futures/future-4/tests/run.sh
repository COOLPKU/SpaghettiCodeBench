#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is tornado_core.
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "${TMPDIR:-/tmp}/mt04-future4.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_4.py" <<'PY'
import gzip

import tornado_core
from tornado_core import Headers, Response, gzip_bytes, should_gzip


def expect(exc, call, label):
    try:
        call()
    except exc:
        return
    raise AssertionError(f"{label}: {exc.__name__} not raised")


def test_compressed_size_boundary():
    payload = b"abc"
    size = len(gzip_bytes(payload))
    assert size > 4
    status, headers, body = Response(body=payload).prepare(
        accept_encoding="gzip", gzip_minimum=1, max_gzip_body=size)
    assert status == 200
    assert len(body) == size
    assert gzip.decompress(body) == payload
    assert headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(size)
    expect(ValueError,
           lambda: Response(body=payload).prepare(
               accept_encoding="gzip", gzip_minimum=1, max_gzip_body=size - 1),
           "one byte over the compressed limit")


def test_tiny_incompressible_payload_is_rejected():
    response = Response(body=b"abc")
    expect(ValueError,
           lambda: response.prepare(accept_encoding="gzip", gzip_minimum=1, max_gzip_body=4),
           "tiny input, oversized member")
    assert response.headers.items() == [], response.headers.items()


def test_limit_is_ignored_without_gzip():
    assert Response(body=b"abc").prepare(accept_encoding="identity", max_gzip_body=0)[2] == b"abc"
    assert Response(body=b"abc").prepare(accept_encoding="gzip", gzip_minimum=1000,
                                         max_gzip_body=0)[2] == b"abc"
    assert Response(body=b"abc").prepare(accept_encoding="gzip", gzip_minimum=1,
                                         max_body=3, max_gzip_body=10 ** 6)[2] != b"abc"
    encoded = Response(headers=Headers(["Content-Encoding: br"]), body=b"abc")
    _, headers, body = encoded.prepare(accept_encoding="gzip", gzip_minimum=1, max_gzip_body=0)
    assert body == b"abc"
    assert headers.get("content-encoding") == "br"
    assert Response(204, body=b"abc").prepare(accept_encoding="gzip", gzip_minimum=1,
                                              max_gzip_body=0)[2] == b""
    assert Response(body=b"abc").prepare(method="HEAD", accept_encoding="gzip",
                                         gzip_minimum=1, max_gzip_body=0)[2] == b""


def test_max_body_is_independent():
    expect(ValueError, lambda: Response(body=b"123").prepare(max_body=2, max_gzip_body=10 ** 6),
           "input limit")
    assert Response(body=b"123").prepare(max_body=3, max_gzip_body=10 ** 6)[2] == b"123"
    expect(ValueError, lambda: Response(body=b"123").prepare(max_body=2, max_gzip_body=1),
           "input limit checked first")


def test_limit_validation():
    for limit in (-1, 1.5, True):
        expect(ValueError, lambda limit=limit: Response().prepare(max_gzip_body=limit),
               f"invalid limit {limit!r}")
    assert Response().prepare(max_gzip_body=None)[2] == b""
    assert Response().prepare(max_gzip_body=0)[2] == b""


def test_error_leaves_headers_untouched():
    response = Response(headers=Headers(["X-A: 1"]), body=b"abc")
    expect(ValueError,
           lambda: response.prepare(accept_encoding="gzip", gzip_minimum=1, max_gzip_body=1),
           "compressed limit")
    assert response.headers.items() == [("X-A", "1")], response.headers.items()
    assert response.headers.get("content-length") is None
    assert response.headers.get("vary") is None


def test_regression_canonical_gzip_path():
    payload = b"x" * 40
    _, headers, body = Response(body=payload).prepare(accept_encoding="gzip", gzip_minimum=1)
    assert gzip.decompress(body) == payload
    assert headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(len(body))
    assert "Accept-Encoding" in tornado_core.parse_vary(headers.get("vary", ""))
    assert should_gzip(b"abcd", "gzip", 4)
    assert not should_gzip(b"abc", "gzip", 4)
    assert gzip_bytes(b"abc") == gzip_bytes(b"abc")


test_compressed_size_boundary()
test_tiny_incompressible_payload_is_rejected()
test_limit_is_ignored_without_gzip()
test_max_body_is_independent()
test_limit_validation()
test_error_leaves_headers_untouched()
test_regression_canonical_gzip_path()
print("future-4 ok")
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" "$work/test_future_4.py"
