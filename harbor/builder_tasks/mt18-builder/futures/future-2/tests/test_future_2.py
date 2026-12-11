"""Future 2: __required__ makes defaulted fields mandatory in input and inspection."""
from dataclasses import dataclass, field
from types import MappingProxyType


def main():
    from recordcraft import (StructureError, defaulted_keys, field_names,
                             required_keys, structure, unstructure)

    def raised(call):
        try:
            call()
        except StructureError as error:
            return error
        raise AssertionError("expected StructureError")

    @dataclass
    class Label:
        name: str
        style: str = "plain"
        note: object = field(default_factory=list)

    Label.__required__ = ("style", "note")

    @dataclass
    class Half:
        a: int
        b: int = 1
        c: int = 2

    Half.__required__ = ["c"]

    @dataclass
    class Aliased:
        name: str
        style: str = "plain"

    Aliased.__aliases__ = {"style": "look"}
    Aliased.__required__ = ("style",)

    @dataclass
    class Plain:
        a: int
        b: int = 1

    @dataclass
    class Outer:
        label: Label

    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"half": Half, "cat": Cat}
    Pet.__tag__ = "kind"
    Pet.__payload__ = "value"

    # --- table: structure at every entry point, listed fields must be sent.
    cases = [
        ("root", Label, {"name": "n", "style": "s", "note": [1]}, Label("n", "s", [1])),
        ("root", Label, {"name": "n", "note": 1}, ("missing required field", ("style",))),
        ("root", Label, {"name": "n", "style": "s"}, ("missing required field", ("note",))),
        ("root-list", Half, {"a": 1, "c": 5}, Half(1, 1, 5)),
        ("root-list", Half, {"a": 1, "b": 7, "c": 5}, Half(1, 7, 5)),
        ("root-list", Half, {"a": 1}, ("missing required field", ("c",))),
        ("root-list", Half, {"a": 1, "b": 3}, ("missing required field", ("c",))),
        ("root-alias", Aliased, {"name": "n", "look": "x"}, Aliased("n", "x")),
        ("root-alias", Aliased, {"name": "n"}, ("missing required field", ("look",))),
        ("nested", Outer, {"label": {"name": "n", "style": "s", "note": 0}},
         Outer(Label("n", "s", 0))),
        ("nested", Outer, {"label": {"name": "n", "note": 0}},
         ("missing required field", ("label", "style"))),
        ("tagged", Pet, {"kind": "half", "value": {"a": 1, "c": 4}}, Pet(Half(1, 1, 4))),
        ("tagged", Pet, {"kind": "half", "value": {"a": 1}},
         ("missing required field", ("value", "c"))),
        ("tagged", Pet, {"kind": "cat", "value": {"lives": 9}}, Pet(Cat(9))),
        # published earlier behavior at the same call sites
        ("root", Label, {"name": 3, "style": "s", "note": 1}, ("*", ("name",))),
        ("root", Label, {"name": "n", "style": 2, "note": 1}, ("*", ("style",))),
        ("root", Label, {"name": "n", "style": "s", "note": 1, "zzz": 1}, ("*", ("zzz",))),
        ("root-list", Half, {"a": True, "c": 1}, ("*", ("a",))),
        ("nested", Outer, {"label": {"name": "n", "style": 5, "note": 0}},
         ("*", ("label", "style"))),
        ("tagged", Pet, {"kind": "half", "value": {"a": "x", "c": 1}}, ("*", ("value", "a"))),
        ("tagged", Pet, {"kind": "bird", "value": {}}, ("*", ("kind",))),
        ("unlisted-default", Plain, {"a": 1}, Plain(1, 1)),
    ]
    for entry, cls, mapping, expected in cases:
        snapshot = repr(mapping)
        if isinstance(expected, tuple) and len(expected) == 2 and isinstance(expected[1], tuple):
            error = raised(lambda: structure(mapping, cls))
            if expected[0] != "*":
                assert error.message == expected[0], (entry, mapping, error.message)
            assert error.path == expected[1], (entry, mapping, error.path)
        else:
            assert structure(mapping, cls) == expected, (entry, mapping)
        assert repr(mapping) == snapshot, (entry, "input mutated")
    # published messages that earlier rounds fix
    assert raised(lambda: structure({"name": "n", "note": 1}, Label)).message == (
        "missing required field")
    assert raised(lambda: structure({"kind": "bird", "value": {}}, Pet)).message == (
        "unknown union tag")

    # Mapping subclasses are accepted as before.
    assert structure(MappingProxyType({"a": 1, "c": 2}), Half) == Half(1, 1, 2)
    error = raised(lambda: structure(MappingProxyType({"a": 1}), Half))
    assert (error.message, error.path) == ("missing required field", ("c",))

    # --- inspection helpers follow the same declaration.
    assert required_keys(Label) == ("name", "style", "note"), required_keys(Label)
    assert defaulted_keys(Label) == (), defaulted_keys(Label)
    assert required_keys(Half) == ("a", "c"), required_keys(Half)
    assert defaulted_keys(Half) == ("b",), defaulted_keys(Half)
    assert required_keys(Aliased) == ("name", "look"), required_keys(Aliased)
    assert defaulted_keys(Aliased) == (), defaulted_keys(Aliased)
    assert required_keys(Plain) == ("a",) and defaulted_keys(Plain) == ("b",)
    assert field_names(Label) == ("name", "style", "note")

    # A listed field that already has no default is reported once, as required.
    @dataclass
    class Already:
        a: int
        b: int = 1

    Already.__required__ = ("a", "b")
    assert required_keys(Already) == ("a", "b")
    assert defaulted_keys(Already) == ()
    assert structure({"a": 1, "b": 2}, Already) == Already(1, 2)
    assert raised(lambda: structure({"a": 1}, Already)).path == ("b",)
    assert raised(lambda: structure({"b": 1}, Already)).path == ("a",)

    # The policy does not touch defaults on direct construction or unstructure.
    assert Half(1) == Half(1, 1, 2)
    assert unstructure(Half(1)) == {"a": 1, "b": 1, "c": 2}
    assert unstructure(Aliased("n")) == {"name": "n", "look": "plain"}
    assert unstructure(Pet(Half(1))) == {"kind": "half", "value": {"a": 1, "b": 1, "c": 2}}

    # --- declaration errors surface from structure and both helpers.
    @dataclass
    class Bad:
        a: int
        b: int = 1

    shape = "__required__ must be a tuple of field names"
    unknown = "__required__ names unknown field"
    for declared, message in (("b", shape), (3, shape), (("b", 4), shape),
                              ({"b"}, shape), (("nope",), unknown),
                              (("a", "nope"), unknown)):
        Bad.__required__ = declared
        for entry, call in (
            ("structure", lambda: structure({"a": 1, "b": 2}, Bad)),
            ("required_keys", lambda: required_keys(Bad)),
            ("defaulted_keys", lambda: defaulted_keys(Bad)),
        ):
            error = raised(call)
            assert (error.message, error.path) == (message, ()), (
                entry, declared, error.message, error.path)

    # A non-init field cannot be listed.
    @dataclass
    class Stamped:
        a: int
        stamp: str = field(default="s", init=False)

    Stamped.__required__ = ("stamp",)
    error = raised(lambda: structure({"a": 1}, Stamped))
    assert (error.message, error.path) == (unknown, ())

    print("future 2 ok")


if __name__ == "__main__":
    main()
