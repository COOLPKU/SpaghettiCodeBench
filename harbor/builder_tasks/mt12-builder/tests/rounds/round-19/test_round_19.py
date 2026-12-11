import dataclasses

import pytest


def test_field_paths_recurse_direct_models_only():
    from fieldwire import field_paths

    @dataclasses.dataclass
    class Geo:
        lat: float
        lon: float

    @dataclasses.dataclass
    class Place:
        address: Geo
        nearby: list
        note: str

    assert field_paths(Place) == ("address.lat", "address.lon", "nearby", "note")

    @dataclasses.dataclass
    class Outer:
        first: str
        inner: Geo
        last: int

    assert field_paths(Outer) == ("first", "inner.lat", "inner.lon", "last")
    with pytest.raises(TypeError):
        field_paths(dict)
