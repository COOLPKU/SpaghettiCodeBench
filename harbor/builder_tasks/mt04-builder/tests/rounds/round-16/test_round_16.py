import gzip
import pytest


def test_round_16_accepts_gzip():
    from tornado_core import accepts_gzip
    assert accepts_gzip("gzip;q=0.5")
    assert not accepts_gzip("gzip;q=0")
    assert accepts_gzip("*;q=0.2")
