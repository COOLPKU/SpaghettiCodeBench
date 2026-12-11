def test_round_08():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure({"x": 1}, int)
    assert caught.value.message == "target must be a dataclass"
    assert structure({"count": 3}, Sample) == Sample(3)
