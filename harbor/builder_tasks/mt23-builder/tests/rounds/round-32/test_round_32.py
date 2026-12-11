import pytest


def test_reference_typed_attributes_are_parsed():
    from entitydsl import parse

    attribute = parse("entity P { owner: ref<Other>; } entity Other {}").entities[0].attributes[0]
    assert (attribute.type, attribute.target) == ("ref", "Other")
