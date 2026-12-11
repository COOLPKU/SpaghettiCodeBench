def test_round_14():
    from dataclasses import dataclass
    from recordcraft import structure, unstructure

    @dataclass
    class User:
        id: int

    User.__aliases__ = {"id": "user_id"}
    assert structure({"user_id": 8}, User) == User(8)
    assert unstructure(User(8)) == {"user_id": 8}
