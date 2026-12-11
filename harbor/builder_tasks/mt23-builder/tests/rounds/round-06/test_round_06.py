import pytest


def test_identifiers_may_contain_digits_after_the_first_character():
    from entitydsl import tokenize

    tokens = tokenize("entity Person2")
    assert [t.value for t in tokens] == ["entity", "Person2"]
