import gzip
import pytest


def test_round_21_counts_fields():
    from tornado_core import Headers
    assert len(Headers()) == 0
    assert len(Headers(["X-A: a", "X-A: b", "X-B: c"])) == 3
    assert len(Headers()) == 0
