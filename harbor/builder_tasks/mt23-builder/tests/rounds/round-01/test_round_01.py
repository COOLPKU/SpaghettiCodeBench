import pytest


def test_identifiers_are_tokens():
    from entitydsl import tokenize

    tokens = tokenize("entity Person")
    assert [(t.kind, t.value) for t in tokens] == [("IDENT", "entity"), ("IDENT", "Person")]
