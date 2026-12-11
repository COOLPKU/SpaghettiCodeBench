def test_round_34():
    from dataclasses import dataclass
    from recordcraft import structure

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"
    pet = structure({"kind": "cat", "value": {"lives": 9}}, Pet)
    assert pet == Pet(Cat(9))
    assert pet.value == Cat(9)
