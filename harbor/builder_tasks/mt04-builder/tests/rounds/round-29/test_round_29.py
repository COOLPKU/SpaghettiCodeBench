import gzip
import pytest


def test_round_29_sets_response_header():
    from tornado_core import Response
    response = Response()
    response.set_header("X-A", "v")
    response.set_header("x-a", "w")
    assert response.headers.get_all("X-A") == ["w"]
    with pytest.raises(ValueError):
        response.set_header("bad name", "v")
