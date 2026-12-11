import dataclasses

import pytest


def test_asdict_encoded_shallow_keys_by_alias_and_keeps_values():
    from fieldwire import asdict_encoded_shallow, wire

    @dataclasses.dataclass
    class Child:
        value: int

    @wire(rename="camel")
    @dataclasses.dataclass
    class Item:
        item_id: int
        child_value: Child

    item = Item(4, Child(8))
    result = asdict_encoded_shallow(item)
    assert list(result) == ["itemId", "childValue"]
    assert result["childValue"] is item.child_value
    assert "item_id" not in result
    with pytest.raises(TypeError):
        asdict_encoded_shallow(Item)
