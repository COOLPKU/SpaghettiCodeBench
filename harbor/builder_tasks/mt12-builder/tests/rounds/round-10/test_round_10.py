import dataclasses

import pytest


def test_asdict_shallow_preserves_nested_value_identity():
    from fieldwire import asdict_shallow

    @dataclasses.dataclass
    class Child:
        n: int

    @dataclasses.dataclass
    class Parent:
        child: Child
        tags: list

    value = Parent(Child(4), ["x"])
    result = asdict_shallow(value)
    assert list(result) == ["child", "tags"]
    assert result["child"] is value.child
    assert result["tags"] is value.tags
    result["tags"] = ["y"]
    assert value.tags == ["x"]
    with pytest.raises(TypeError):
        asdict_shallow(Parent)
