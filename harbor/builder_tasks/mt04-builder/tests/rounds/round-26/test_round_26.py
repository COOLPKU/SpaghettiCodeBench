import gzip
import pytest


def test_round_26_sets_body():
    from tornado_core import Response
    response = Response(body=b"old")
    response.set_body(b"ok")
    assert response.body == b"ok"
    with pytest.raises(TypeError):
        response.set_body("text")
    assert response.body == b"ok"
