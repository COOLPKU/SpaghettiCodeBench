import pytest


def test_unsupported_attribute_types_are_rejected():
    from entitydsl import parse

    with pytest.raises(ValueError, match="unsupported type"):
        parse("entity P { x: float; }")
