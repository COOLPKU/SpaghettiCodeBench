def test_round_32():
    from dataclasses import dataclass, field
    from recordcraft import defaulted_keys

    @dataclass
    class Sample:
        count: int

    @dataclass
    class Label:
        name: str
        style: str = "plain"

    @dataclass
    class Bucket:
        items: list = field(default_factory=list)

    assert defaulted_keys(Label) == ("style",)
    assert defaulted_keys(Bucket) == ("items",)
    assert defaulted_keys(Sample) == ()
