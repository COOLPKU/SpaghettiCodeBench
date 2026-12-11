import gzip
import pytest


def test_round_03_joins_duplicate_values():
    from tornado_core import Headers
    headers = Headers(["X-A: one", "x-a: two"])
    assert headers.get("X-A") == "one,two"
    assert headers.get("X-B", "fallback") == "fallback"
