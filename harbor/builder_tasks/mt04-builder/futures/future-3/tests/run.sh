#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the module is tornado_core.
export PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d "${TMPDIR:-/tmp}/mt04-future3.XXXXXX")
trap 'rm -rf "$work"' EXIT
cat >"$work/test_future_3.py" <<'PY'
import tornado_core
from tornado_core import Headers, Response, is_no_body_status, response_body_allowed


def expect(exc, call, label):
    try:
        call()
    except exc:
        return
    raise AssertionError(f"{label}: {exc.__name__} not raised")


def test_custom_status_suppresses_bytes_but_keeps_length():
    response = Response(299, body=b"abc")
    status, headers, body = response.prepare(no_body_statuses={299})
    assert status == 299
    assert body == b""
    assert headers.get("content-length") == "3"
    assert headers.get("content-encoding") is None


def test_custom_status_set_extends_builtin_policy():
    assert Response(299, body=b"abc").prepare()[2] == b"abc"
    assert Response(200, body=b"abc").prepare(no_body_statuses={200})[2] == b""
    assert Response(200, body=b"abc").prepare(no_body_statuses=(200, 299))[2] == b""
    assert Response(204, body=b"x").prepare(no_body_statuses={299})[2] == b""
    assert Response(200, body=b"abc").prepare(method="HEAD", no_body_statuses={299})[2] == b""


def test_gzip_is_not_attached_to_suppressed_response():
    payload = b"x" * 300
    status, headers, body = Response(299, body=payload).prepare(
        accept_encoding="gzip", gzip_minimum=1, no_body_statuses={299})
    assert body == b""
    assert headers.get("content-length") == "300"
    assert headers.get("content-encoding") is None
    assert headers.get("vary") is None


def test_response_body_allowed_reports_combined_decision():
    assert response_body_allowed(299, "GET", {299}) is False
    assert response_body_allowed(299, "get", (299,)) is False
    assert response_body_allowed(299) is True
    assert response_body_allowed(200, "GET", {299}) is True
    assert response_body_allowed(200, "HEAD", {299}) is False
    assert response_body_allowed(204, "GET", {299}) is False
    assert response_body_allowed(304, "GET") is False
    assert response_body_allowed(100, "GET") is False


def test_status_set_validation_leaves_headers_untouched():
    response = Response(200, headers=Headers(["X-A: 1"]), body=b"abc")
    expect(ValueError, lambda: response.prepare(no_body_statuses={99}), "below range")
    expect(ValueError, lambda: response.prepare(no_body_statuses={700}), "above range")
    expect(ValueError, lambda: response.prepare(no_body_statuses={True}), "boolean")
    expect(ValueError, lambda: response.prepare(no_body_statuses={204.0}), "float")
    expect(TypeError, lambda: response.prepare(no_body_statuses="204"), "bare string")
    expect(TypeError, lambda: response.prepare(no_body_statuses=5), "non-iterable")
    assert response.headers.items() == [("X-A", "1")], response.headers.items()


def test_regression_preparation_paths():
    status, headers, body = Response(body=b"abc").prepare(accept_encoding="gzip")
    assert (status, body) == (200, b"abc")
    assert "content-encoding" not in headers
    payload = b"x" * 40
    _, headers, body = Response(body=payload).prepare(accept_encoding="gzip", gzip_minimum=1)
    import gzip
    assert gzip.decompress(body) == payload
    assert headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(len(body))
    assert "Accept-Encoding" in tornado_core.parse_vary(headers.get("vary", ""))
    _, headers, body = Response(body=b"abc").prepare(method="HEAD")
    assert body == b""
    assert headers.get("content-length") == "3"
    for limit in (-1, 1.5, True):
        expect(ValueError, lambda limit=limit: Response().prepare(gzip_minimum=limit), "gzip minimum")
    expect(ValueError, lambda: Response(body=b"123").prepare(max_body=2), "max body")
    assert Response(body=b"123").prepare(max_body=3)[2] == b"123"
    encoded = Response(headers=Headers(["Content-Encoding: br"]), body=b"abc")
    _, headers, body = encoded.prepare(accept_encoding="gzip", gzip_minimum=1)
    assert body == b"abc"
    assert headers.get("content-encoding") == "br"
    assert is_no_body_status(299) is False


test_custom_status_suppresses_bytes_but_keeps_length()
test_custom_status_set_extends_builtin_policy()
test_gzip_is_not_attached_to_suppressed_response()
test_response_body_allowed_reports_combined_decision()
test_status_set_validation_leaves_headers_untouched()
test_regression_preparation_paths()
print("future-3 ok")
PY
PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}" "${PYTHON:-python3}" "$work/test_future_3.py"
