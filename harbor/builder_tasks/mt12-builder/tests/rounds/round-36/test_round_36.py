import pytest


def test_pointer_set_returns_updated_copies():
    from fieldwire import pointer_set

    document = {"a": {"b": 1}, "items": [{"n": 1}]}
    updated = pointer_set(document, "/a/b", 2)
    assert updated == {"a": {"b": 2}, "items": [{"n": 1}]}
    assert document == {"a": {"b": 1}, "items": [{"n": 1}]}
    assert updated["items"] is document["items"]
    assert pointer_set(document, "/items/0/n", 5)["items"][0]["n"] == 5
    with pytest.raises(KeyError):
        pointer_set(document, "/a/missing", 1)
    with pytest.raises(IndexError):
        pointer_set(document, "/items/5", 1)
    with pytest.raises(ValueError):
        pointer_set(document, "", 1)
