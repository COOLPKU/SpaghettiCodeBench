import gzip
import pytest


def test_round_01_parses_one_field():
    from tornado_core import Headers
    headers = Headers(["X-A: one"])
    assert headers.get("x-a") == "one"
    assert headers.get("X-B") is None
