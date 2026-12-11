import pytest


def test_braces_are_single_character_tokens():
    from entitydsl import tokenize

    tokens = tokenize("entity Person { }")
    assert [(t.kind, t.value) for t in tokens if t.value in "{}"] == [("{", "{"), ("}", "}")]
