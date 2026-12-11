def test_profile_summary():
    from stackprofile import Profile,profile_summary
    assert profile_summary(Profile([(["a"],.5),(["a"],.5)]))=={"sample_count":2,"total_duration":1.0,"distinct_stack_count":1}
