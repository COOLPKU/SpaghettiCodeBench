import dataclasses

import pytest


def test_encode_name_uses_metadata_alias_or_python_name():
    from fieldwire import fields

    @dataclasses.dataclass
    class Entry:
        account_id: int = dataclasses.field(metadata={"encode_name": "accountId"})
        status: str = "open"

    info = {item.name: item for item in fields(Entry)}
    assert info["account_id"].encode_name == "accountId"
    assert info["status"].encode_name == "status"

    @dataclasses.dataclass
    class Broken:
        value: int = dataclasses.field(metadata={"encode_name": 3})

    with pytest.raises(ValueError):
        fields(Broken)
