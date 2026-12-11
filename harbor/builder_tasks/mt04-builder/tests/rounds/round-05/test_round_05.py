import gzip
import pytest


def test_round_05_replaces_a_field():
    from tornado_core import Headers
    headers = Headers(["X-A: a", "X-B: b", "X-A: c"])
    headers.set("x-a", "z")
    assert headers.get_all("X-A") == ["z"]
    assert headers.get("X-B") == "b"
    with pytest.raises(ValueError):
        headers.set("X-C", "bad\x01value")
