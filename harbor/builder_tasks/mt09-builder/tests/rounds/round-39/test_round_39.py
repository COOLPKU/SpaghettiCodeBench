def test_profile_sample_count():
    from stackprofile import Profile,profile_sample_count
    assert profile_sample_count(Profile([(["a"],1)]))==1
