def test_round_35():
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
        structure({"kind": "bird", "value": {}}, Pet)
    assert caught.value.message == "unknown union tag"
    assert structure({"kind": "cat", "value": {"lives": 1}}, Pet).value == Cat(1)
