def test_round_20():
    from dataclasses import dataclass, field
    from recordcraft import structure

    @dataclass
    class Ticket:
        ident: int
        stamp: str = field(init=False, default="auto")

    assert structure({"ident": 1, "stamp": "x"}, Ticket) == Ticket(1)
    assert structure({"ident": 1}, Ticket) == Ticket(1)
