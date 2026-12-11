import pytest


def test_string_literals_are_decoded_tokens():
    from entitydsl import tokenize

    tokens = tokenize('entity P { name: text = "Ada"; }')
    assert [t.value for t in tokens if t.kind == "STRING"] == ["Ada"]
    assert [t.value for t in tokens if t.kind == "STRING"][0] != '\"Ada\"'
