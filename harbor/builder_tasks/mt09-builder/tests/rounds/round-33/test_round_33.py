def test_profile_inclusive_cost_query():
    from stackprofile import Profile,profile_inclusive_time
    assert profile_inclusive_time(Profile([(["a"],.5)]),"a")==.5
