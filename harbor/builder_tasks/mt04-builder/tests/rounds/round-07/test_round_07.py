import gzip
import pytest


def test_round_07_removes_a_field():
    from tornado_core import Headers
    headers = Headers(["X-A: a", "X-A: b", "X-B: c"])
    assert headers.remove("x-a") == 2
    assert headers.get_all("X-A") == []
    assert headers.get("X-B") == "c"
    assert headers.remove("X-A") == 0
