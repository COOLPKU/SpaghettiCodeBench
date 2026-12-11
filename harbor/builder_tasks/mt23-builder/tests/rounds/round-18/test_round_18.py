import pytest


def test_integer_defaults_are_parsed():
    from entitydsl import parse

    attribute = parse("entity P { age: int = 4; }").entities[0].attributes[0]
    assert attribute.default == 4
    assert isinstance(attribute.default, int)
