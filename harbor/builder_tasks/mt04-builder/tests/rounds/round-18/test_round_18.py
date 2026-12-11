import gzip
import pytest


def test_round_18_parses_vary():
    from tornado_core import parse_vary
    assert parse_vary("Accept, accept, Origin") == ["Accept", "Origin"]
    assert parse_vary("") == []
