import gzip
import pytest


def test_round_06_appends_a_field():
    from tornado_core import Headers
    headers = Headers(["X-A: a"])
    headers.add("x-a", "b")
    assert headers.get_all("X-A") == ["a", "b"]
    assert headers.get("X-A") == "a,b"
