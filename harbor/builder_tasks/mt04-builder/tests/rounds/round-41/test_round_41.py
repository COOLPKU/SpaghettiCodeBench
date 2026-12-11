import gzip
import pytest


def test_round_41_skips_encoded_payload():
    from tornado_core import Headers, Response
    response = Response(headers=Headers(["Content-Encoding: br"]), body=b"abc")
    status, headers, body = response.prepare(accept_encoding="gzip", gzip_minimum=1)
    assert body == b"abc"
    assert headers.get("content-encoding") == "br"
