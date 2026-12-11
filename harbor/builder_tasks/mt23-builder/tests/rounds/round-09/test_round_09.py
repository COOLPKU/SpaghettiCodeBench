import pytest


def test_escaped_quotes_are_decoded():
    from entitydsl import tokenize

    tokens = tokenize('entity P { name: text = "a\\"b"; }')
    assert [t.value for t in tokens if t.kind == "STRING"] == ['a"b']
