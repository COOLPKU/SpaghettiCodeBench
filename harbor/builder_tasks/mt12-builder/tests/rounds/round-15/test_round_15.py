import dataclasses

import pytest


def test_from_mapping_builds_flat_python_named_models():
    from fieldwire import from_mapping

    @dataclasses.dataclass
    class Entry:
        item_id: int
        note: str = "n"

    assert from_mapping(Entry, {"item_id": 4}) == Entry(4)
    assert from_mapping(Entry, {"item_id": 2, "extra": 1}) == Entry(2)
    with pytest.raises(ValueError):
        from_mapping(Entry, {})
    with pytest.raises(TypeError):
        from_mapping(Entry, [("item_id", 1)])
