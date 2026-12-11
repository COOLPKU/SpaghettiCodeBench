def test_round_36():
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
        structure({}, Pet)
    assert caught.value.message == "missing union tag"
