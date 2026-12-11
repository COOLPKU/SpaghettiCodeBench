"""Future 5: unstructure(validate=True) re-checks field values like structure."""
from dataclasses import dataclass, field


def main():
    from recordcraft import StructureError, structure, unstructure

    def raised(call):
        try:
            call()
        except StructureError as error:
            return error
        raise AssertionError("expected StructureError")

    @dataclass
    class Sample:
        count: int

    @dataclass
    class Person:
        name: str
        age: int

    @dataclass
    class Flag:
        active: bool

    @dataclass
    class Score:
        score: float

    @dataclass
    class User:
        user_id: int
        nick: str = "n"

    User.__aliases__ = {"user_id": "uid", "nick": "handle"}

    @dataclass
    class Address:
        zip: int

    @dataclass
    class Customer:
        address: Address
        label: str = "c"

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"

    @dataclass
    class Kennel:
        pet: Pet

    @dataclass
    class Box:
        value: object

    @dataclass
    class Bag:
        items: list

    @dataclass
    class Bucket:
        items: object = field(default_factory=list)

    # (entry point, instance, equivalent input mapping or None, class,
    #  expected path)
    bad = [
        ("root-int", Sample("x"), {"count": "x"}, Sample, ("count",)),
        ("root-int-bool", Sample(True), {"count": True}, Sample, ("count",)),
        ("root-int-float", Sample(1.5), {"count": 1.5}, Sample, ("count",)),
        ("root-str", Person(2, 3), {"name": 2, "age": 3}, Person, ("name",)),
        ("root-str-second", Person("a", "3"), {"name": "a", "age": "3"}, Person, ("age",)),
        ("root-bool", Flag(0), {"active": 0}, Flag, ("active",)),
        ("root-float", Score(1), {"score": 1}, Score, ("score",)),
        ("alias", User("x"), {"uid": "x"}, User, ("uid",)),
        ("alias-second", User(1, 2), {"uid": 1, "handle": 2}, User, ("handle",)),
        ("nested", Customer(Address("bad")), {"address": {"zip": "bad"}}, Customer,
         ("address", "zip")),
        ("nested-sibling", Customer(Address(1), 5), {"address": {"zip": 1}, "label": 5},
         Customer, ("label",)),
        ("tagged", Pet(Cat("x")), {"kind": "cat", "value": {"lives": "x"}}, Pet,
         ("value", "lives")),
        ("tagged-in-record", Kennel(Pet(Cat("x"))),
         {"pet": {"kind": "cat", "value": {"lives": "x"}}}, Kennel,
         ("pet", "value", "lives")),
        ("unsupported", Bag([]), {"items": []}, Bag, ("items",)),
        ("object-holds-record", Box(Cat("x")), {"lives": "x"}, Cat, ("value", "lives")),
    ]
    for entry, instance, mapping, cls, path in bad:
        expected = raised(lambda: structure(mapping, cls))
        before = repr(instance)
        error = raised(lambda: unstructure(instance, validate=True))
        assert error.message == expected.message, (entry, error.message, expected.message)
        assert error.path == path, (entry, error.path)
        assert repr(instance) == before, (entry, "instance mutated")

    # A nested field that is not a dataclass instance.
    customer = Customer({"zip": 1})
    error = raised(lambda: unstructure(customer, validate=True))
    assert (error.message, error.path) == ("value must be a dataclass instance",
                                          ("address",)), (error.message, error.path)
    assert unstructure(Customer(Address(3)), validate=True) == {
        "address": {"zip": 3}, "label": "c"}
    error = raised(lambda: unstructure(Kennel("cat"), validate=True))
    assert (error.message, error.path) == ("value must be a dataclass instance",
                                          ("pet",))

    # Valid instances are unchanged by validation and round-trip through structure.
    valid = [
        Sample(4), Person("Ada", 37), Flag(False), Score(1.5), User(8), User(8, "h"),
        Customer(Address(12)), Customer(Address(1), "z"), Pet(Cat(9)),
        Kennel(Pet(Cat(2))), Box(None), Box(7), Box([1, "x"]), Box(Cat(3)),
    ]
    for instance in valid:
        plain = unstructure(instance)
        assert unstructure(instance, validate=True) == plain, instance
        assert unstructure(instance, validate=False) == plain, instance
    assert unstructure(User(8), validate=True) == {"uid": 8, "handle": "n"}
    assert unstructure(Kennel(Pet(Cat(2))), validate=True) == {
        "pet": {"kind": "cat", "value": {"lives": 2}}}
    assert structure(unstructure(Customer(Address(12)), validate=True), Customer) == (
        Customer(Address(12)))
    assert unstructure(Box(Cat(3)), validate=True) == {"value": {"lives": 3}}

    # validate=False is accepted and leaves valid output untouched.
    assert unstructure(Bucket([1])) == {"items": [1]}
    assert unstructure(Bucket([1]), validate=False) == {"items": [1]}

    # Root errors are unchanged and carry the empty path.
    for value in ({"count": 1}, Sample):
        for kwargs in ({}, {"validate": True}):
            error = raised(lambda: unstructure(value, **kwargs))
            assert (error.message, error.path) == (
                "value must be a dataclass instance", ()), (value, kwargs)

    # structure itself is not affected.
    assert structure({"count": 4}, Sample) == Sample(4)
    assert raised(lambda: structure({"count": "x"}, Sample)).path == ("count",)

    print("future 5 ok")


if __name__ == "__main__":
    main()
