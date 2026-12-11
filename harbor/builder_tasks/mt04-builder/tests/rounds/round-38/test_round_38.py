import gzip
import pytest


def test_round_38_prepares_gzip():
    from tornado_core import Response, parse_vary
    payload = b"x" * 40
    status, headers, body = Response(body=b"abc").prepare(accept_encoding="gzip")
    assert body == b"abc"
    assert "content-encoding" not in headers
    _, headers, body = Response(body=payload).prepare(accept_encoding="gzip", gzip_minimum=1)
    assert gzip.decompress(body) == payload
    assert headers.get("content-encoding") == "gzip"
    assert headers.get("content-length") == str(len(body))
    assert "Accept-Encoding" in parse_vary(headers.get("vary", ""))
