import dataclasses

import pytest


def test_replace_path_copies_without_mutating_original():
    from fieldwire import replace_path

    @dataclasses.dataclass
    class Inner:
        names: list

    @dataclasses.dataclass
    class Outer:
        child: Inner
        count: int

    obj = Outer(Inner(["a"]), 2)
    new = replace_path(obj, "child.names", ["b"])
    assert new == Outer(Inner(["b"]), 2)
    assert obj == Outer(Inner(["a"]), 2)
    assert new.child is not obj.child

    @dataclasses.dataclass(frozen=True)
    class Frozen:
        n: int

    assert replace_path(Frozen(1), "n", 2) == Frozen(2)
    with pytest.raises(KeyError):
        replace_path(obj, "child.missing", 1)
    with pytest.raises(TypeError):
        replace_path(obj, "count.x", 1)
    with pytest.raises(ValueError):
        replace_path(obj, "", 1)
