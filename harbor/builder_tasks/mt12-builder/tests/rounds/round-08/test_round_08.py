import dataclasses

import pytest


def test_wire_rename_kebab_and_explicit_alias_precedence():
    from fieldwire import fields, wire

    @wire(rename="kebab")
    @dataclasses.dataclass
    class Row:
        item_id: str
        plain: str

    assert [item.encode_name for item in fields(Row)] == ["item-id", "plain"]

    @dataclasses.dataclass
    class Mixed:
        item_id: int = dataclasses.field(metadata={"encode_name": "itemId"})

    wire(Mixed, rename="kebab")
    assert fields(Mixed)[0].encode_name == "itemId"
    with pytest.raises(ValueError):
        wire(Mixed, rename="snake")
