def test_frame_filtered_profile():
    from stackprofile import Profile,filter_profile_frame
    assert len(filter_profile_frame(Profile([(["a"],1),(["b"],1)]),"a")["samples"])==1
