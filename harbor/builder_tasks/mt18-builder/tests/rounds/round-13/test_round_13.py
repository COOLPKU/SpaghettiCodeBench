def test_round_13():
    from dataclasses import dataclass
    from recordcraft import unstructure

    @dataclass
    class User:
        id: int

    User.__aliases__ = {"id": "user_id"}
    assert unstructure(User(2)) == {"user_id": 2}
