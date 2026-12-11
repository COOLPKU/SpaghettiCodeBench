import dataclasses

import pytest


def test_from_mapping_strict_rejects_unknown_and_missing_keys():
    from fieldwire import from_mapping

    @dataclasses.dataclass
    class Entry:
        item_id: int
        note: str = "n"

    with pytest.raises(ValueError):
        from_mapping(Entry, {"item_id": 1, "extra": 2}, strict=True)
    assert from_mapping(Entry, {"item_id": 1, "extra": 2}) == Entry(1)
    with pytest.raises(ValueError):
        from_mapping(Entry, {"extra": 2})

    @dataclasses.dataclass
    class Aliased:
        item_id: int = dataclasses.field(metadata={"encode_name": "itemId"})

    assert from_mapping(Aliased, {"itemId": 3}, encoded=True, strict=True) == Aliased(3)
