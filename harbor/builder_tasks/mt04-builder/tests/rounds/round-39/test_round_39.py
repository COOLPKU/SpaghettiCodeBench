import gzip
import pytest


def test_round_39_suppresses_bodyless_bytes():
    from tornado_core import Response
    status, headers, body = Response(body=b"abc").prepare(method="HEAD")
    assert (status, body) == (200, b"")
    assert headers.get("content-length") == "3"
    assert Response(204, body=b"x").prepare()[2] == b""
