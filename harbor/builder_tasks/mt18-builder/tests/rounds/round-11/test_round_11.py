def test_round_11():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure({"count": "x"}, Sample)
    assert caught.value.path == ("count",)
