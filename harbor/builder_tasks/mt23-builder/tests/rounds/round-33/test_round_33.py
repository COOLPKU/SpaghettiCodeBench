import pytest


def test_references_resolve_to_declared_entities():
    from entitydsl import parse, resolve

    model = resolve(parse("entity P { owner: ref<Other>; } entity Other {}"))
    assert model.entities[0].attributes[0].target is model.entities[1]
