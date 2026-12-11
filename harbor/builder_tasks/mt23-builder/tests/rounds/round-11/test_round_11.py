import pytest


def test_hash_comments_are_skipped():
    from entitydsl import tokenize

    tokens = tokenize("# note\nentity P")
    assert [t.value for t in tokens] == ["entity", "P"]
