import pytest


def test_resolve_pointer_decodes_tilde_escapes():
    from fieldwire import resolve_pointer

    document = {"a/b": {"c~d": 1}, "m~n": {"p/q": [2]}}
    assert resolve_pointer(document, "/a~1b/c~0d") == 1
    assert resolve_pointer(document, "/m~0n/p~1q/0") == 2
    for pointer in ("/a~2b", "/a~"):
        with pytest.raises(ValueError):
            resolve_pointer(document, pointer)
