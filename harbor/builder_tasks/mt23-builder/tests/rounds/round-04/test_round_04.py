import pytest


def test_tokens_record_end_offsets():
    from entitydsl import tokenize

    tokens = tokenize("entity Person")
    assert [t.end for t in tokens] == [6, 13]
    assert tokens[0].end - tokens[0].start == len(tokens[0].value)
