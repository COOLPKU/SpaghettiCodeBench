import gzip
import pytest


def test_round_25_creates_response():
    from tornado_core import Headers, Response
    response = Response()
    assert (response.status, response.body) == (200, b"")
    assert response.headers.items() == []
    with pytest.raises(ValueError):
        Response(700)
    with pytest.raises(TypeError):
        Response(body="text")
