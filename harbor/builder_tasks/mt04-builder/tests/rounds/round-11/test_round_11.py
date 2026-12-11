import gzip
import pytest


def test_round_11_parses_accept_encoding():
    from tornado_core import parse_accept_encoding
    assert parse_accept_encoding("gzip, br;q=0.5") == {"gzip": 1.0, "br": 0.5}
    assert parse_accept_encoding(" GZIP ; q=0.25 ") == {"gzip": 0.25}
    assert parse_accept_encoding("") == {}
    assert parse_accept_encoding("gzip,,  ") == {"gzip": 1.0}
