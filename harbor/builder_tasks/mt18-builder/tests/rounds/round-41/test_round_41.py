def test_round_41():
    from dataclasses import dataclass
    from recordcraft import structure, unstructure

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Bare:
        value: object

    Bare.__variants__ = {"cat": Cat}
    assert structure({"kind": "cat", "value": {"lives": 9}}, Bare).value == Cat(9)
    assert unstructure(Bare(Cat(9))) == {"kind": "cat", "value": {"lives": 9}}
