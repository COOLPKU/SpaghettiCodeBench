import gzip
import pytest


def test_round_35_decides_gzip():
    from tornado_core import should_gzip
    assert should_gzip(b"abcd", "gzip", 4)
    assert not should_gzip(b"abc", "gzip", 4)
    assert not should_gzip(b"abcd", "identity")
