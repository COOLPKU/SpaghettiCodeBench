import dataclasses

import pytest


def test_wire_rename_camel_computes_encoded_names():
    from fieldwire import fields, wire

    @wire(rename="camel")
    @dataclasses.dataclass
    class Item:
        item_id: int
        quantity: int = 1
        _hidden: int = 0

    assert {item.name: item.encode_name for item in fields(Item)} == {
        "item_id": "itemId",
        "quantity": "quantity",
        "_hidden": "hidden",
    }
    assert wire(Item, rename=None) is Item
    with pytest.raises(ValueError):
        wire(Item, rename="shout")
    with pytest.raises(TypeError):
        wire(dict, rename="camel")
