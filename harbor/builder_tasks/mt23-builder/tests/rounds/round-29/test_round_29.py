import pytest


def test_missing_entity_name_is_rejected():
    from entitydsl import parse

    with pytest.raises(ValueError, match="entity name"):
        parse("entity {}")
