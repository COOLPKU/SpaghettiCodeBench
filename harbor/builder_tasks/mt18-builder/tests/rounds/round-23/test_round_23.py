def test_round_23():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Maybe:
        value: object = None

    @dataclass
    class Sample:
        count: int

    assert structure({"value": 5}, Maybe) == Maybe(5)
    assert structure({"value": None}, Maybe) == Maybe(None)
    with pytest.raises(StructureError):
        structure({"count": None}, Sample)
