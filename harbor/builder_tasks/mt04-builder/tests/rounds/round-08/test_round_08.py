import gzip
import pytest


def test_round_08_preserves_wire_order():
    from tornado_core import Headers
    headers = Headers(["x-A: 1", "B: 2", "X-A: 3"])
    assert headers.items() == [("x-A", "1"), ("B", "2"), ("X-A", "3")]
