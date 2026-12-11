import gzip
import pytest


def test_round_37_prepares_identity():
    from tornado_core import Response
    response = Response(body=b"abc")
    status, headers, body = response.prepare()
    assert (status, body) == (200, b"abc")
    assert headers.get("content-length") == "3"
