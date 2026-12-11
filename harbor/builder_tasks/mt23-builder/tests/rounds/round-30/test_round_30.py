import pytest


def test_trailing_input_is_rejected():
    from entitydsl import parse

    with pytest.raises(ValueError, match="trailing input"):
        parse("entity P {} junk")
