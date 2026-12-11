import gzip
import pytest


def test_round_02_rejects_malformed_lines():
    from tornado_core import Headers
    for line in ["broken", "X-A: a\x00b", "X-A: a\r\nB: c", ": value"]:
        with pytest.raises(ValueError):
            Headers([line])
    assert Headers(["X-A: ok"]).get("x-a") == "ok"
