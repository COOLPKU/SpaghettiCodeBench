"""Future 1: __ignore_extra__ drops only the listed undeclared input keys."""
from dataclasses import dataclass

from recordcraft import StructureError, structure, unstructure


def raises(call):
    try:
        call()
    except StructureError as error:
        return error
    raise AssertionError("expected StructureError")


def main():
    # Canonical messages of the repository under test for plain records (the
    # future only requires that listed keys change, not the wording).
    @dataclass
    class Probe:
        count: int
        score: float

    UNKNOWN = raises(lambda: structure({"count": 1, "score": 1.0, "zz": 1}, Probe)).message
    EXPECTED_INT = raises(lambda: structure({"count": "3", "score": 1.0}, Probe)).message
    EXPECTED_FLOAT = raises(lambda: structure({"count": 1, "score": "1.5"}, Probe)).message

    @dataclass
    class Record:
        count: int
        label: str = "x"

    Record.__ignore_extra__ = ("legacy", "trace_v1")

    # Listed keys are dropped and their values are never inspected.
    sentinel = object()
    record = structure({"count": 3, "legacy": sentinel, "trace_v1": [1, 2]}, Record)
    assert record == Record(3), record
    assert unstructure(record) == {"count": 3, "label": "x"}, unstructure(record)

    # A list declaration is accepted as well.
    @dataclass
    class Listed:
        count: int

    Listed.__ignore_extra__ = ["old"]
    assert structure({"count": 1, "old": "whatever"}, Listed) == Listed(1)

    # Unlisted keys still raise, reporting the first key in sorted order.
    error = raises(lambda: structure({"count": 3, "zeta": 1, "alpha": 2}, Record))
    assert error.message == UNKNOWN, error.message
    assert error.path == ("alpha",), error.path

    # A single unlisted key is still rejected.
    error = raises(lambda: structure({"count": 3, "other": 1}, Record))
    assert (error.message, error.path) == (UNKNOWN, ("other",)), error.path

    # A record without the declaration rejects every undeclared key.
    @dataclass
    class Plain:
        count: int

    error = raises(lambda: structure({"count": 3, "legacy": 1}, Plain))
    assert (error.message, error.path) == (UNKNOWN, ("legacy",))
    assert structure({"count": 3}, Plain) == Plain(3)

    # A listed key that is also a declared field key is not asserted: the
    # published text does not say whether the field or the allowlist wins.

    # Invalid declarations fail before any field is processed.
    @dataclass
    class Broken:
        count: int

    for bad in ("legacy", {"legacy"}, {"legacy": 1}, 3, None, ("legacy", 4)):
        Broken.__ignore_extra__ = bad
        error = raises(lambda: structure({"count": 1, "legacy": 2}, Broken))
        assert error.message == "__ignore_extra__ must be a tuple of strings", (
            bad, error.message)
        assert error.path == (), (bad, error.path)

    # The allowlist is per class: an outer declaration does not shield the
    # nested record, which uses its own class metadata.
    @dataclass
    class Inner:
        age: int

    @dataclass
    class Outer:
        who: Inner

    Outer.__ignore_extra__ = ("tmp",)
    error = raises(lambda: structure({"who": {"age": 4, "tmp": 1}}, Outer))
    assert (error.message, error.path) == (UNKNOWN, ("who", "tmp")), error.path

    Inner.__ignore_extra__ = ("tmp",)
    assert structure({"who": {"age": 4, "tmp": 1}}, Outer) == Outer(Inner(4))

    # Scalar checks for declared fields are untouched.
    error = raises(lambda: structure({"count": "3", "legacy": 1}, Record))
    assert (error.message, error.path) == (EXPECTED_INT, ("count",))

    # Aliases and defaults keep working next to the allowlist.
    @dataclass
    class Aliased:
        score: float
        note: str = "n"

    Aliased.__aliases__ = {"score": "grade"}
    Aliased.__ignore_extra__ = ("stale",)
    assert structure({"grade": 1.5, "stale": "x"}, Aliased) == Aliased(1.5)
    assert structure({"grade": 1.5}, Aliased) == Aliased(1.5, "n")
    error = raises(lambda: structure({"grade": "1.5"}, Aliased))
    assert (error.message, error.path) == (EXPECTED_FLOAT, ("grade",))

    # Tagged union conversion ignores record metadata as before.
    @dataclass
    class Cat:
        lives: int

    @dataclass
    class Pet:
        value: object

    Pet.__variants__ = {"cat": Cat}
    assert structure({"kind": "cat", "value": {"lives": 9}}, Pet).value == Cat(9)

    print("future 1 ok")


if __name__ == "__main__":
    main()
