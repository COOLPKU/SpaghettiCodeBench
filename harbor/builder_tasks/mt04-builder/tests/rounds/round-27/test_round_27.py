import gzip
import pytest


def test_round_27_sets_status():
    from tornado_core import Response
    response = Response()
    response.set_status(304)
    assert response.status == 304
    with pytest.raises(ValueError):
        response.set_status(99)
    assert response.status == 304
