def test_round_05():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Flag:
        active: bool

    assert structure({"active": False}, Flag) == Flag(False)
    with pytest.raises(StructureError):
        structure({"active": 0}, Flag)
