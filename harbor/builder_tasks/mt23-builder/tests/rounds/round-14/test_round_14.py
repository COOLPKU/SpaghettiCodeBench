import pytest


def test_non_string_source_is_rejected():
    from entitydsl import tokenize

    with pytest.raises(TypeError, match="must be a string"):
        tokenize(b"entity P")
