def test_round_40():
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
        structure({"kind": "cat", "value": {"lives": "x"}}, Pet)
    assert caught.value.message == "expected int"
    assert caught.value.path == ("value", "lives")
