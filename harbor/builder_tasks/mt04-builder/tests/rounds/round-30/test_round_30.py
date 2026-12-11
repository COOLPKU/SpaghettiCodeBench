import gzip
import pytest


def test_round_30_appends_response_header():
    from tornado_core import Response
    response = Response()
    response.add_header("X-A", "a")
    response.add_header("X-A", "b")
    assert response.headers.get_all("x-a") == ["a", "b"]
    assert response.headers.get("X-A") == "a,b"
