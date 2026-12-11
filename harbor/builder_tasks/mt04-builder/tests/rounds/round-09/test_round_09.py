import gzip
import pytest


def test_round_09_splits_header_tokens():
    from tornado_core import Headers
    headers = Headers(["Connection: Keep-Alive, close", "Connection: Upgrade"])
    assert headers.tokens("connection") == ["keep-alive", "close", "upgrade"]
    assert Headers(["X-A: , one ,"]).tokens("X-A") == ["one"]
