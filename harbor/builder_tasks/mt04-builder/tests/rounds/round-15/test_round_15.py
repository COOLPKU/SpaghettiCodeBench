import gzip
import pytest


def test_round_15_chooses_encoding_by_quality():
    from tornado_core import choose_encoding
    assert choose_encoding("gzip;q=0.1, identity;q=0.9") == "identity"
    assert choose_encoding("gzip;q=0.5, identity;q=0.5") == "gzip"
    assert choose_encoding("gzip;q=0, identity;q=0") is None
