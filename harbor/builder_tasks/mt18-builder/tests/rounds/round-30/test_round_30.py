def test_round_30():
    from dataclasses import dataclass, field
    from recordcraft import field_names

    @dataclass
    class Pair:
        left: int
        right: int

    @dataclass
    class Ticket:
        ident: int
        stamp: str = field(init=False, default="auto")

    @dataclass
    class Empty:
        pass

    assert field_names(Pair) == ("left", "right")
    assert field_names(Ticket) == ("ident", "stamp")
    assert field_names(Empty) == ()
