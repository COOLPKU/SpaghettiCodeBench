def test_select_frames():
    from stackprofile import build_tree,select_frames
    assert [n["name"] for n in select_frames(build_tree([(["a"],1)]),lambda n:n["hits"]==1)]==["a"]
