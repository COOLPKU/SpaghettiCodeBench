import pytest


def test_colon_and_semicolon_are_punctuation_tokens():
    from entitydsl import tokenize

    tokens = tokenize("entity P { name: text; }")
    assert [(t.kind, t.value) for t in tokens if t.value in (":", ";")] == [(":", ":"), (";", ";")]
