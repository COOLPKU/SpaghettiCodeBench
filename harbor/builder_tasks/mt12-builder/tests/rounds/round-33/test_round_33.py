import pytest


def test_resolve_pointer_traverses_object_keys():
    from fieldwire import resolve_pointer

    document = {"a": {"b": 2}, "": {"x": 1}}
    assert resolve_pointer(document, "") is document
    assert resolve_pointer(document, "/a/b") == 2
    assert resolve_pointer(document, "/") == {"x": 1}
    with pytest.raises(KeyError):
        resolve_pointer(document, "/a/missing")
    with pytest.raises(ValueError):
        resolve_pointer(document, "a/b")
    with pytest.raises(TypeError):
        resolve_pointer(document, 3)
