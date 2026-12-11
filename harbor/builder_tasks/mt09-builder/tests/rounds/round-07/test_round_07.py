def test_find_missing_frame():
    from stackprofile import build_tree,find_frame
    assert find_frame(build_tree([]),"missing") is None
