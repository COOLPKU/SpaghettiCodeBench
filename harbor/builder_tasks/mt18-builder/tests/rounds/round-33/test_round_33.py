def test_round_33():
    from dataclasses import dataclass
    from recordcraft import field_types

    @dataclass
    class Person:
        name: str
        age: int

    @dataclass
    class Empty:
        pass

    assert field_types(Person) == {"name": str, "age": int}
    assert field_types(Empty) == {}
