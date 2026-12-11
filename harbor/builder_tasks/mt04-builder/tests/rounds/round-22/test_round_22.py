import gzip
import pytest


def test_round_22_clears_headers():
    from tornado_core import Headers
    headers = Headers(["X-A: a", "X-B: b"])
    headers.clear()
    assert len(headers) == 0
    assert headers.get("X-A") is None
