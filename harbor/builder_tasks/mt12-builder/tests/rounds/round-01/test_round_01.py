import dataclasses

import pytest


def test_fields_describes_plain_dataclass_fields():
    from fieldwire import fields

    @dataclasses.dataclass
    class Entry:
        item_id: int
        note: str = "n"
        tags: list = dataclasses.field(default_factory=list)

    result = fields(Entry)
    assert [info.name for info in result] == ["item_id", "note", "tags"]
    assert result[0].type is int
    assert result[1].type is str
    assert result[1].default == "n"
    assert result[0].default is dataclasses.MISSING
    assert result[0].default_factory is dataclasses.MISSING
    assert result[2].default_factory is list


def test_fields_rejects_non_dataclass_types():
    from fieldwire import fields

    class Plain:
        value: int

    with pytest.raises(TypeError):
        fields(Plain)
    with pytest.raises(TypeError):
        fields(dict)
