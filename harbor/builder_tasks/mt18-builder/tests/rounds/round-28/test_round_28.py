def test_round_28():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class BadList:
        id: int

    @dataclass
    class BadValue:
        id: int

    BadList.__aliases__ = ["id"]
    BadValue.__aliases__ = {"id": 3}
    with pytest.raises(StructureError) as caught:
        structure({"id": 1}, BadList)
    assert caught.value.message == "aliases must be a mapping"
    with pytest.raises(StructureError) as caught:
        structure({"id": 1}, BadValue)
    assert caught.value.message == "aliases must map field names to strings"
