import gzip
import pytest


def test_round_33_classifies_bodyless_status():
    from tornado_core import is_no_body_status
    for status in (100, 101, 204, 304):
        assert is_no_body_status(status)
    for status in (200, 201, 404, 500):
        assert not is_no_body_status(status)
