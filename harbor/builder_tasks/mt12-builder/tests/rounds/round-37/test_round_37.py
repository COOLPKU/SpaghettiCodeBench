import pytest


def test_pointer_add_inserts_and_replaces():
    from fieldwire import pointer_add

    document = {"items": [1, 2], "meta": {}}
    assert pointer_add(document, "/items/1", 9)["items"] == [1, 9, 2]
    assert pointer_add(document, "/items/-", 3)["items"] == [1, 2, 3]
    assert pointer_add(document, "/meta/new", True)["meta"] == {"new": True}
    assert document == {"items": [1, 2], "meta": {}}
    with pytest.raises(ValueError):
        pointer_add(document, "", 1)
    with pytest.raises(IndexError):
        pointer_add(document, "/items/4", 1)
