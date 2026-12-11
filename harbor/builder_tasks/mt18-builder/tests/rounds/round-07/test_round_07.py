def test_round_07():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure([], Sample)
    assert caught.value.message == "expected mapping"
    assert structure({"count": 2}, Sample) == Sample(2)
