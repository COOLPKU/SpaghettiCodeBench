import pytest


def test_tokens_record_start_offsets():
    from entitydsl import tokenize

    tokens = tokenize("entity Person")
    assert [t.start for t in tokens] == [0, 7]
