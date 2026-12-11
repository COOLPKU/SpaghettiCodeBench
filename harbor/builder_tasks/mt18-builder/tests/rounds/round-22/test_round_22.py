def test_round_22():
    from dataclasses import dataclass
    from types import MappingProxyType
    from recordcraft import structure

    @dataclass
    class Sample:
        count: int

    assert structure(MappingProxyType({"count": 1}), Sample) == Sample(1)
