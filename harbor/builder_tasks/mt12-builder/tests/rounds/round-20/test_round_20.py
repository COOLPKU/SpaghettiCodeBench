import dataclasses

import pytest


def test_get_path_returns_original_nested_value():
    from fieldwire import get_path

    @dataclasses.dataclass
    class Inner:
        names: list

    @dataclasses.dataclass
    class Outer:
        child: Inner
        count: int

    obj = Outer(Inner(["a"]), 2)
    assert get_path(obj, "child.names") is obj.child.names
    assert get_path(obj, "count") == 2
    with pytest.raises(KeyError):
        get_path(obj, "unknown")
    with pytest.raises(TypeError):
        get_path(obj, "count.x")
    with pytest.raises(ValueError):
        get_path(obj, "child.")
    with pytest.raises(ValueError):
        get_path(obj, "child..names")
