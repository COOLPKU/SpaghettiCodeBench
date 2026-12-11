def test_round_01():
    from dataclasses import dataclass
    from recordcraft import structure, unstructure, StructureError

    @dataclass
    class Sample:
        count: int

    assert structure({"count": 4}, Sample) == Sample(4)
    assert unstructure(Sample(4)) == {"count": 4}
    error = StructureError("broken", ("count",))
    assert isinstance(error, ValueError)
    assert error.message == "broken"
    assert error.path == ("count",)
