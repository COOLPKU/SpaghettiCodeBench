def test_round_18():
    from dataclasses import dataclass
    from recordcraft import structure

    @dataclass
    class Label:
        name: str
        style: str = "plain"

    assert structure({"name": "N"}, Label) == Label("N", "plain")
    assert structure({"name": "N", "style": "x"}, Label) == Label("N", "x")
