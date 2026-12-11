def test_round_12():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure({}, Sample)
    assert caught.value.message == "missing required field"
    assert str(caught.value) == "missing required field at $['count']"
