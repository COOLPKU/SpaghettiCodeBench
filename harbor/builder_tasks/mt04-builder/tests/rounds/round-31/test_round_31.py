import gzip
import pytest


def test_round_31_removes_response_header():
    from tornado_core import Response
    response = Response()
    response.set_header("X-A", "v")
    assert response.remove_header("x-a") == 1
    assert response.remove_header("x-a") == 0
