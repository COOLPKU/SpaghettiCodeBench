def test_round_02():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    assert structure({"count": 1}, Sample) == Sample(1)
    with pytest.raises(StructureError):
        structure({"count": 1, "extra": 2}, Sample)
