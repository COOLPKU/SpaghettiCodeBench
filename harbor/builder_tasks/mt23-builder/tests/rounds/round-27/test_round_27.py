import pytest


def test_duplicate_attribute_names_are_rejected():
    from entitydsl import parse

    with pytest.raises(ValueError, match="duplicate attribute"):
        parse("entity P { x: text; x: int; }")
