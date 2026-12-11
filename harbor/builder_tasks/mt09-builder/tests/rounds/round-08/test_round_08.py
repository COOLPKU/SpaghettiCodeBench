def test_filter_frame_names():
    from stackprofile import build_tree,filter_frames
    assert [n["name"] for n in filter_frames(build_tree([(["a","b"],1)]),{"b"})]==["b"]
