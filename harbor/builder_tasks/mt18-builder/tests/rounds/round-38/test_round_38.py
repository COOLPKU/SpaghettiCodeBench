def test_round_38():
    from dataclasses import dataclass
    from recordcraft import unstructure

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"
    assert unstructure(Pet(Cat(9))) == {"kind": "cat", "value": {"lives": 9}}
