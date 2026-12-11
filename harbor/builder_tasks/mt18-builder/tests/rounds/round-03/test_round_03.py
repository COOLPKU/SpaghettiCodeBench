def test_round_03():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    assert structure({"count": 4}, Sample) == Sample(4)
    with pytest.raises(StructureError):
        structure({"count": True}, Sample)
    with pytest.raises(StructureError):
        structure({"count": 4.0}, Sample)
