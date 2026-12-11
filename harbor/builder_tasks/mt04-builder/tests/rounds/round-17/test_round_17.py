import gzip
import pytest


def test_round_17_lists_accepted_encodings():
    from tornado_core import accepted_encodings
    assert accepted_encodings("gzip;q=0, identity") == ["identity"]
    assert accepted_encodings("gzip") == ["gzip", "identity"]
