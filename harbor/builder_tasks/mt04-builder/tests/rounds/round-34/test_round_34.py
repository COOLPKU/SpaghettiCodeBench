import gzip
import pytest


def test_round_34_applies_body_policy():
    from tornado_core import response_body_allowed
    assert response_body_allowed(200, "GET")
    assert not response_body_allowed(200, "head")
    assert not response_body_allowed(204, "GET")
