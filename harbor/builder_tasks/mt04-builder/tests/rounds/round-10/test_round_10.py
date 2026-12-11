import gzip
import pytest


def test_round_10_reports_containment():
    from tornado_core import Headers
    assert "x-a" in Headers(["X-A: "])
    assert "X-B" not in Headers(["X-A: v"])
