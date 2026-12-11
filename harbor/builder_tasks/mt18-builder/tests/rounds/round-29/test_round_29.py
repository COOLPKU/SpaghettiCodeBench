def test_round_29():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Sample:
        count: int

    with pytest.raises(StructureError) as caught:
        structure({"count": 1, "z": 2, "a": 3}, Sample)
    assert caught.value.message == "unknown field"
    assert caught.value.path == ("a",)
