def test_profile_frame_names_preorder():
    from stackprofile import Profile,profile_frame_names
    assert profile_frame_names(Profile([(["a","b"],1)]))==["<root>","a","b"]
