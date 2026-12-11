import dataclasses

import pytest


def test_asdict_converts_nested_models_and_sequences():
    from fieldwire import asdict

    @dataclasses.dataclass
    class Child:
        n: int
        tags: list

    @dataclasses.dataclass
    class Parent:
        child: Child
        items: list

    value = Parent(Child(4, ["a"]), [Child(5, [])])
    result = asdict(value)
    assert result == {"child": {"n": 4, "tags": ["a"]}, "items": [{"n": 5, "tags": []}]}
    result["child"]["tags"].append("b")
    assert value.child.tags == ["a"]
    with pytest.raises(TypeError):
        asdict(Parent)
