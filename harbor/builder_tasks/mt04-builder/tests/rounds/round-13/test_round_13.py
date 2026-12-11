import gzip
import pytest


def test_round_13_applies_wildcard_quality():
    from tornado_core import encoding_quality, parse_accept_encoding
    parsed = parse_accept_encoding("*;q=0.4, gzip;q=0.9")
    assert encoding_quality(parsed, "br") == 0.4
    assert encoding_quality(parsed, "gzip") == 0.9
    assert encoding_quality(parse_accept_encoding("gzip"), "br") == 0.0
