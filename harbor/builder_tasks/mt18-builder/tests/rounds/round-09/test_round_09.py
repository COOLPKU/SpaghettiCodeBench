def test_round_09():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure({}, Sample)
    assert caught.value.message == "missing required field"
