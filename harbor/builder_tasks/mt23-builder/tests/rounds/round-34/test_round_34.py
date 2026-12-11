import pytest


def test_unresolved_references_are_rejected():
    from entitydsl import parse, resolve

    with pytest.raises(ValueError, match="unresolved reference"):
        resolve(parse("entity P { owner: ref<Other>; }"))
