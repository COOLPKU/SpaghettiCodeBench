"""Future 3: __converters__ runs on the raw input before the exact type check."""
from dataclasses import dataclass

from recordcraft import StructureError, structure, unstructure


def raises(call):
    try:
        call()
    except StructureError as error:
        return error
    raise AssertionError("expected StructureError")


def main():
    # Canonical (unconverted) messages of the repository under test: the
    # future only requires that they are preserved, not their wording.
    @dataclass
    class Probe:
        count: int

    ORD_INT = raises(lambda: structure({"count": "x"}, Probe)).message
    UNKNOWN = raises(lambda: structure({"count": 1, "zz": 1}, Probe)).message

    calls = []

    def to_float(value):
        calls.append(value)
        return float(value)

    @dataclass
    class Score:
        score: float
        count: int

    Score.__converters__ = {"score": to_float}

    # The converter runs before the exact-type check, so a string converts.
    calls.clear()
    assert structure({"score": "3.5", "count": 2}, Score) == Score(3.5, 2)
    assert calls == ["3.5"], calls

    # An already-correct value still passes through the converter exactly once.
    calls.clear()
    assert structure({"score": 1.25, "count": 2}, Score).score == 1.25
    assert calls == [1.25], calls

    # Converter failures surface as StructureError at the field path.
    calls.clear()
    error = raises(lambda: structure({"score": "abc", "count": 1}, Score))
    assert (error.message, error.path) == ("converter failed", ("score",)), (
        error.message, error.path)
    assert calls == ["abc"], calls

    # Undeclared fields keep the canonical exact typing.
    error = raises(lambda: structure({"score": 1.0, "count": "2"}, Score))
    assert (error.message, error.path) == (ORD_INT, ("count",))

    # A converter that succeeds with the wrong exact type reaches the
    # ordinary type check and keeps its ordinary message.
    @dataclass
    class Wrong:
        count: int

    Wrong.__converters__ = {"count": str}
    error = raises(lambda: structure({"count": 5}, Wrong))
    assert (error.message, error.path) == (ORD_INT, ("count",)), (
        error.message, error.path)

    # Converters run for fields reached through an alias and the reported
    # path keeps the external alias key.
    @dataclass
    class Aliased:
        score: float

    Aliased.__aliases__ = {"score": "grade"}
    Aliased.__converters__ = {"score": float}
    assert structure({"grade": "2.5"}, Aliased) == Aliased(2.5)
    error = raises(lambda: structure({"grade": "nope"}, Aliased))
    assert (error.message, error.path) == ("converter failed", ("grade",))

    # Nested records convert with their own class metadata and their own path.
    @dataclass
    class Inner:
        depth: int

    Inner.__converters__ = {"depth": int}

    @dataclass
    class Outer:
        who: Inner

    assert structure({"who": {"depth": "7"}}, Outer) == Outer(Inner(7))
    error = raises(lambda: structure({"who": {"depth": "x"}}, Outer))
    assert (error.message, error.path) == ("converter failed", ("who", "depth"))

    # Declaration shape is validated up front.
    @dataclass
    class Bad:
        count: int

    for bad in ("count", ["count"], {"count": 3}, 1, None):
        Bad.__converters__ = bad
        error = raises(lambda: structure({"count": 1}, Bad))
        assert (error.message, error.path) == (
            "converters must map field names to callables", ()), (
            bad, error.message, error.path)

    # Regression: a record without converters is untouched.
    @dataclass
    class Plain:
        count: int
        label: str = "x"

    assert structure({"count": 1}, Plain) == Plain(1)
    assert unstructure(Plain(1)) == {"count": 1, "label": "x"}
    error = raises(lambda: structure({"count": "1"}, Plain))
    assert (error.message, error.path) == (ORD_INT, ("count",))

    # Regression: unknown and missing keys keep their canonical errors.
    error = raises(lambda: structure({"count": 1, "extra": 2}, Plain))
    assert (error.message, error.path) == (UNKNOWN, ("extra",))
    error = raises(lambda: structure({}, Plain))
    assert (error.message, error.path) == ("missing required field", ("count",))

    print("future 3 ok")


if __name__ == "__main__":
    main()
