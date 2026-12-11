import pytest


def test_pointer_remove_returns_reduced_copies():
    from fieldwire import pointer_remove

    document = {"a": {"b": 1, "c": 2}, "items": [1, 2]}
    assert pointer_remove(document, "/a/b") == {"a": {"c": 2}, "items": [1, 2]}
    assert pointer_remove(document, "/items/0") == {"a": {"b": 1, "c": 2}, "items": [2]}
    assert document == {"a": {"b": 1, "c": 2}, "items": [1, 2]}
    with pytest.raises(KeyError):
        pointer_remove(document, "/a/missing")
    with pytest.raises(IndexError):
        pointer_remove(document, "/items/9")
    with pytest.raises(ValueError):
        pointer_remove(document, "")
