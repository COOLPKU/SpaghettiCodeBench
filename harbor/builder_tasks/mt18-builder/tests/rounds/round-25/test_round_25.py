def test_round_25():
    from dataclasses import dataclass
    import pytest
    from recordcraft import unstructure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        unstructure(Sample)
    assert caught.value.message == "value must be a dataclass instance"
    assert unstructure(Sample(2)) == {"count": 2}
