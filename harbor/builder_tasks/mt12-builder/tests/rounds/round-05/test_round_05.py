import dataclasses

import pytest


def test_fields_dict_keys_by_python_name_and_is_fresh():
    from fieldwire import fields, fields_dict

    @dataclasses.dataclass
    class Entry:
        account_id: int
        note: str = "n"

    mapping = fields_dict(Entry)
    assert list(mapping) == ["account_id", "note"]
    assert isinstance(mapping["account_id"], type(fields(Entry)[0]))
    assert mapping["account_id"].type is int
    mapping.clear()
    assert list(fields_dict(Entry(1))) == ["account_id", "note"]
    with pytest.raises(TypeError):
        fields_dict("entry")
