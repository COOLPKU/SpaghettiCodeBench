def test_pointer_paths_enumerates_leaves_in_order():
    from fieldwire import pointer_paths

    document = {"a": {"b": 1, "c": []}, "items": [True, {"d": None}], "empty": {}, "a/b": 2}
    assert pointer_paths(document) == (
        "/a/b",
        "/a/c",
        "/items/0",
        "/items/1/d",
        "/empty",
        "/a~1b",
    )
    assert pointer_paths(7) == ("",)
