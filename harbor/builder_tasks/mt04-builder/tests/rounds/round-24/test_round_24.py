import gzip
import pytest


def test_round_24_validates_status():
    from tornado_core import normalize_status
    assert normalize_status(204) == 204
    assert normalize_status(100) == 100
    for value in (99, 600, True, "200"):
        with pytest.raises(ValueError):
            normalize_status(value)
