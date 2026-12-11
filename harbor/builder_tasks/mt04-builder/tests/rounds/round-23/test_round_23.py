import gzip
import pytest


def test_round_23_sets_all_values():
    from tornado_core import Headers
    headers = Headers(["X-A: old", "X-B: keep"])
    headers.set_all("x-a", ["1", "2"])
    assert headers.items() == [("x-a", "1"), ("x-a", "2"), ("X-B", "keep")]
    headers.set_all("X-A", [])
    assert headers.get_all("X-A") == []
