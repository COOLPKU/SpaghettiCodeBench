import gzip
import pytest


def test_round_20_copies_headers():
    from tornado_core import Headers
    original = Headers(["X-A: a", "X-A: b"])
    clone = original.copy()
    clone.add("X-A", "c")
    assert original.get_all("X-A") == ["a", "b"]
    assert clone.get_all("X-A") == ["a", "b", "c"]
