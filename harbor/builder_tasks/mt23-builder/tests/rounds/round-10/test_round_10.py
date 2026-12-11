import pytest


def test_whitespace_is_not_a_token():
    from entitydsl import tokenize

    tokens = tokenize("entity\t\n  P")
    assert [t.value for t in tokens] == ["entity", "P"]
