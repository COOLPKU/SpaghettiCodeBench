import gzip
import pytest


def test_round_14_defaults_identity_quality():
    from tornado_core import encoding_quality, parse_accept_encoding
    assert encoding_quality(parse_accept_encoding("gzip"), "identity") == 1.0
    assert encoding_quality(parse_accept_encoding("identity;q=0.2"), "identity") == 0.2
