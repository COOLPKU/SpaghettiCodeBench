def test_round_39():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"
    with pytest.raises(StructureError) as caught:
        structure({"kind": "cat"}, Pet)
    assert caught.value.message == "missing union payload"
    assert structure({"kind": "cat", "value": {"lives": 3}}, Pet).value == Cat(3)
