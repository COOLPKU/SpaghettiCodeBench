import pytest


def test_invalid_characters_are_reported():
    from entitydsl import tokenize

    with pytest.raises(ValueError, match="invalid character"):
        tokenize("entity @")
