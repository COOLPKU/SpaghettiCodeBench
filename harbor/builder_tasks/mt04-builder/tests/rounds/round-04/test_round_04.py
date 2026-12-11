import gzip
import pytest


def test_round_04_exposes_physical_values():
    from tornado_core import Headers
    headers = Headers(["X-A: one", "X-A: two"])
    assert headers.get_all("x-a") == ["one", "two"]
    assert headers.get_all("missing") == []
