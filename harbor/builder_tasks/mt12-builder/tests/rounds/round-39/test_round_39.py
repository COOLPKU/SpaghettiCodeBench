def test_pointer_exists_returns_false_without_raising():
    from fieldwire import pointer_exists

    document = {"a": {"b": 1}, "items": [1]}
    assert pointer_exists(document, "") is True
    assert pointer_exists(document, "/a/b") is True
    assert pointer_exists(document, "/a/c") is False
    assert pointer_exists(document, "/items/2") is False
    assert pointer_exists(document, "not-a-pointer") is False
    assert pointer_exists(document, "/a~2b") is False
