import gzip
import pytest


def test_round_28_sets_content_type():
    from tornado_core import Response
    response = Response()
    response.set_content_type("text/plain; charset=utf-8")
    assert response.headers.get("content-type") == "text/plain; charset=utf-8"
    with pytest.raises(ValueError):
        response.set_content_type("text/plain\r\nX-A: 1")
    assert "X-A" not in response.headers
