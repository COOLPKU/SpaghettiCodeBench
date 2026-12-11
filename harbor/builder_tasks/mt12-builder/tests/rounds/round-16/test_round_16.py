import dataclasses

import pytest


def test_from_mapping_handles_encoded_keys_and_nested_models():
    from fieldwire import from_mapping

    @dataclasses.dataclass
    class Child:
        value: int

    @dataclasses.dataclass
    class Parent:
        child_value: Child = dataclasses.field(metadata={"encode_name": "childValue"})
        count: int = 0

    assert from_mapping(Parent, {"childValue": {"value": 6}}, encoded=True) == Parent(Child(6))
    assert from_mapping(Parent, {"child_value": {"value": 7}}) == Parent(Child(7))
    with pytest.raises(ValueError):
        from_mapping(Parent, {"child_value": {"value": 1}, "childValue": {"value": 2}})
