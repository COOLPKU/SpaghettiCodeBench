import pytest


def test_duplicate_entity_names_are_rejected():
    from entitydsl import parse

    with pytest.raises(ValueError, match="duplicate entity"):
        parse("entity P {} entity P {}")
