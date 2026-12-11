import gzip
import pytest


def test_round_32_reports_content_length():
    from tornado_core import content_length
    assert content_length("é".encode()) == 2
    assert content_length(b"") == 0
