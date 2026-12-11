import gzip
import pytest


def test_round_40_validates_preparation_bounds():
    from tornado_core import Response
    for limit in (-1, 1.5, True):
        with pytest.raises(ValueError):
            Response().prepare(gzip_minimum=limit)
    with pytest.raises(ValueError):
        Response(body=b"123").prepare(max_body=2)
    response = Response(body=b"123")
    response.prepare(max_body=3)
    assert response.body == b"123"
