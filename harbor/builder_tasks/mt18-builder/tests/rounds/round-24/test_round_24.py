def test_round_24():
    from dataclasses import dataclass
    import pytest
    from recordcraft import unstructure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        unstructure({"count": 1})
    assert caught.value.message == "value must be a dataclass instance"
    assert unstructure(Sample(1)) == {"count": 1}
