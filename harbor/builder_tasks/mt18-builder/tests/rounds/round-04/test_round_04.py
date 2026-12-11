def test_round_04():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Person:
        name: str
        age: int

    assert structure({"name": "Ada", "age": 37}, Person) == Person("Ada", 37)
    with pytest.raises(StructureError):
        structure({"name": 2, "age": 3}, Person)
