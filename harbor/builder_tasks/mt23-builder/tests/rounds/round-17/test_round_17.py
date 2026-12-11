import pytest


def test_one_typed_attribute_is_parsed():
    from entitydsl import parse

    attribute = parse("entity P { name: text; }").entities[0].attributes[0]
    assert (attribute.name, attribute.type) == ("name", "text")
