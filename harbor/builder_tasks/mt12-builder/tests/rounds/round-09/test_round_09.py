import dataclasses

import pytest


def test_field_by_encode_name_uses_aliases_only():
    from fieldwire import field_by_encode_name

    @dataclasses.dataclass
    class Entry:
        account_id: int = dataclasses.field(metadata={"encode_name": "accountId"})
        status: str = "open"

    assert field_by_encode_name(Entry, "accountId").name == "account_id"
    assert field_by_encode_name(Entry(2), "status").default == "open"
    with pytest.raises(KeyError):
        field_by_encode_name(Entry, "account_id")
