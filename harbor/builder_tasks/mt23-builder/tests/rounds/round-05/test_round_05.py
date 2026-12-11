import pytest


def test_identifiers_may_start_with_underscore():
    from entitydsl import tokenize

    tokens = tokenize("entity _Person")
    assert tokens[1].value == "_Person"
