import dataclasses

import pytest


def test_fields_accepts_dataclass_instances():
    from fieldwire import fields

    @dataclasses.dataclass
    class Entry:
        value: int

    assert [info.name for info in fields(Entry(3))] == ["value"]
    assert [info.name for info in fields(Entry)] == ["value"]
    with pytest.raises(TypeError):
        fields(3)
