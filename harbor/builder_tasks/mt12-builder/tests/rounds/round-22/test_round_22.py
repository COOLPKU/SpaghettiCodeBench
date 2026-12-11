import dataclasses

import pytest


def test_replace_fields_validates_names_and_keeps_original():
    from fieldwire import replace_fields

    @dataclasses.dataclass(frozen=True)
    class Entry:
        item_id: int
        note: str = "n"

    original = Entry(1)
    assert replace_fields(original, note="x") == Entry(1, "x")
    assert original == Entry(1)
    with pytest.raises(KeyError):
        replace_fields(original, missing=2)
    with pytest.raises(TypeError):
        replace_fields(Entry, note="x")
