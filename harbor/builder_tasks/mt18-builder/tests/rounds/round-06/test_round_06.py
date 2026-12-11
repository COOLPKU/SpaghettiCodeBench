def test_round_06():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Score:
        score: float

    assert structure({"score": 1.5}, Score) == Score(1.5)
    with pytest.raises(StructureError):
        structure({"score": 1}, Score)
