import pytest


def test_unterminated_strings_are_reported():
    from entitydsl import tokenize

    with pytest.raises(ValueError, match="unterminated"):
        tokenize('entity P { x: text = "oops; }')
