import pytest


def test_resolve_pointer_walks_array_indices():
    from fieldwire import resolve_pointer

    document = {"values": ["first", {"deep": True}]}
    assert resolve_pointer(document, "/values/0") == "first"
    assert resolve_pointer(document, "/values/1/deep") is True
    with pytest.raises(IndexError):
        resolve_pointer(document, "/values/2")
    for token in ("-", "-1", "01", "1.0", "x", ""):
        with pytest.raises(ValueError):
            resolve_pointer(document, "/values/" + token)
