def test_round_27():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Weird:
        count: int

    Weird.__aliases__ = {"missing": "m"}
    with pytest.raises(StructureError) as caught:
        structure({"count": 1}, Weird)
    assert caught.value.message.startswith("alias names unknown field")
