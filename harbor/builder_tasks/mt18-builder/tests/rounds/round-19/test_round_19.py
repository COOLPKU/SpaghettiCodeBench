def test_round_19():
    from dataclasses import dataclass, field
    from recordcraft import structure, unstructure

    @dataclass
    class Bucket:
        items: list = field(default_factory=list)

    assert structure({}, Bucket) == Bucket([])
    assert unstructure(Bucket([1])) == {"items": [1]}
