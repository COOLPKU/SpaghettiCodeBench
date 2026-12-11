import gzip
import pytest


def test_round_12_disables_malformed_quality():
    from tornado_core import parse_accept_encoding
    assert parse_accept_encoding("gzip;q=bad") == {"gzip": 0.0}
    assert parse_accept_encoding("br;q") == {"br": 0.0}
    assert parse_accept_encoding("deflate;q=2") == {"deflate": 0.0}
    assert parse_accept_encoding("identity;q=-0.5") == {"identity": 0.0}
