def test_round_31():
    from dataclasses import dataclass
    from recordcraft import required_keys

    @dataclass
    class Sample:
        count: int

    @dataclass
    class User:
        id: int

    @dataclass
    class Label:
        name: str
        style: str = "plain"

    User.__aliases__ = {"id": "user_id"}
    assert required_keys(Sample) == ("count",)
    assert required_keys(User) == ("user_id",)
    assert required_keys(Label) == ("name",)
