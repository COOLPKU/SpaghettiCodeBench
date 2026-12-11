def test_round_26():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, unstructure, StructureError

    @dataclass
    class Duplicate:
        left: int
        right: int

    Duplicate.__aliases__ = {"left": "x", "right": "x"}
    with pytest.raises(StructureError) as caught:
        structure({"x": 1}, Duplicate)
    assert caught.value.message == "ambiguous field aliases"
    with pytest.raises(StructureError):
        unstructure(Duplicate(1, 2))
