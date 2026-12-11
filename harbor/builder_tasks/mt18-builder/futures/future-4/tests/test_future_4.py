"""Future 4: __omit_defaults__ trims default-valued fields from unstructure."""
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
    class Item:
        sku: str
        qty: int = 1
        note: str = ""
        tags: object = field(default_factory=list)

    Item.__omit_defaults__ = True

    @dataclass
    class Loose:
        sku: str
        qty: int = 1
        tags: object = field(default_factory=list)

    @dataclass
    class Explicit(Loose):
        pass

    Explicit.__omit_defaults__ = False

    @dataclass
    class Renamed:
        sku: str
        qty: int = 1
        note: str = "n/a"

    Renamed.__aliases__ = {"qty": "quantity", "note": "memo"}
    Renamed.__omit_defaults__ = True

    @dataclass
    class Order:
        # The outer class does not declare the flag; Item and Loose do/don't.
        item: Item
        loose: Loose
        title: str = "t"

    @dataclass
    class Titled:
        # The outer class trims, but Loose (nested) does not.
        loose: Loose
        title: str = "t"

    Titled.__omit_defaults__ = True

    @dataclass
    class Cat:
        lives: int = 9
        name: str = "tom"

    Cat.__omit_defaults__ = True

    @dataclass
    class Dog:
        name: str = "rex"

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat, "dog": Dog}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"

    @dataclass
    class Home:
        pet: Pet
        rooms: int = 2

    Home.__omit_defaults__ = True

    # (entry point, instance, expected output)
    cases = [
        ("root", Item("a"), {"sku": "a"}),
        ("root", Item("a", 2), {"sku": "a", "qty": 2}),
        ("root", Item("a", 1, "x"), {"sku": "a", "note": "x"}),
        ("root", Item("a", 1, "", [1]), {"sku": "a", "tags": [1]}),
        ("root", Item("a", 1, "", []), {"sku": "a"}),
        ("root", Item("a", 3, "x", [2]), {"sku": "a", "qty": 3, "note": "x", "tags": [2]}),
        ("root-required-falsy", Item(""), {"sku": ""}),
        ("flag-absent", Loose("a"), {"sku": "a", "qty": 1, "tags": []}),
        ("flag-false", Explicit("a"), {"sku": "a", "qty": 1, "tags": []}),
        ("alias", Renamed("a"), {"sku": "a"}),
        ("alias", Renamed("a", 5), {"sku": "a", "quantity": 5}),
        ("alias", Renamed("a", 1, "m"), {"sku": "a", "memo": "m"}),
        ("alias", Renamed("a", 5, "m"), {"sku": "a", "quantity": 5, "memo": "m"}),
        ("nested-own-flag", Order(Item("a"), Loose("b")),
         {"item": {"sku": "a"}, "loose": {"sku": "b", "qty": 1, "tags": []}, "title": "t"}),
        ("nested-own-flag", Order(Item("a", 4), Loose("b", 2, [1]), "z"),
         {"item": {"sku": "a", "qty": 4}, "loose": {"sku": "b", "qty": 2, "tags": [1]},
          "title": "z"}),
        ("outer-flag-only", Titled(Loose("b")), {"loose": {"sku": "b", "qty": 1, "tags": []}}),
        ("outer-flag-only", Titled(Loose("b"), "z"),
         {"loose": {"sku": "b", "qty": 1, "tags": []}, "title": "z"}),
        ("tagged-payload", Pet(Cat()), {"kind": "cat", "value": {}}),
        ("tagged-payload", Pet(Cat(3)), {"kind": "cat", "value": {"lives": 3}}),
        ("tagged-payload", Pet(Cat(9, "kit")), {"kind": "cat", "value": {"name": "kit"}}),
        ("tagged-payload-no-flag", Pet(Dog()), {"kind": "dog", "value": {"name": "rex"}}),
        ("tagged-in-record", Home(Pet(Cat())), {"pet": {"kind": "cat", "value": {}}}),
        ("tagged-in-record", Home(Pet(Cat(2)), 5),
         {"pet": {"kind": "cat", "value": {"lives": 2}}, "rooms": 5}),
        ("tagged-in-record", Home(Pet(Dog())),
         {"pet": {"kind": "dog", "value": {"name": "rex"}}}),
    ]
    for entry, instance, expected in cases:
        before = repr(instance)
        assert unstructure(instance) == expected, (entry, unstructure(instance))
        assert repr(instance) == before, (entry, "instance mutated")
        # Round trip: omitted fields come back through the dataclass defaults.
        assert structure(unstructure(instance), type(instance)) == instance, (entry, "round trip")

    # Fresh default-factory values are compared, never shared with the instance.
    item = Item("a")
    item.tags.append(1)
    assert unstructure(item) == {"sku": "a", "tags": [1]}
    assert Item("b").tags == []

    # --- the declaration must be a bool.
    @dataclass
    class Bad:
        sku: str
        qty: int = 1

    @dataclass
    class Holder:
        bad: Bad

    @dataclass
    class Wrap:
        value: object

    Wrap.__variants__ = {"bad": Bad}
    Wrap.__tag__ = "kind"
    Wrap.__payload__ = "value"

    for declared in ("yes", 1, [True]):
        Bad.__omit_defaults__ = declared
        for entry, build in (("root", lambda: Bad("a")),
                             ("nested", lambda: Holder(Bad("a"))),
                             ("tagged", lambda: Wrap(Bad("a")))):
            instance = build()
            error = raised(lambda: unstructure(instance))
            assert error.message == "__omit_defaults__ must be a bool", (
                entry, declared, error.message)
    Bad.__omit_defaults__ = False
    assert unstructure(Bad("a")) == {"sku": "a", "qty": 1}
    Bad.__omit_defaults__ = True
    assert unstructure(Holder(Bad("a"))) == {"bad": {"sku": "a"}}
    assert unstructure(Wrap(Bad("a", 2))) == {"kind": "bad", "value": {"sku": "a", "qty": 2}}

    # --- published earlier unstructure behavior at the same call sites.
    error = raised(lambda: unstructure({"sku": "a"}))
    assert error.message == "value must be a dataclass instance"
    error = raised(lambda: unstructure(Item))
    assert error.message == "value must be a dataclass instance"
    assert unstructure(Item("a", 2)) == {"sku": "a", "qty": 2}
    # Unrelated structure behavior is untouched by the flag.
    assert structure({"sku": "a"}, Item) == Item("a")
    error = raised(lambda: structure({"sku": "a", "extra": 1}, Item))
    assert error.path == ("extra",)

    print("future 4 ok")


if __name__ == "__main__":
    main()
