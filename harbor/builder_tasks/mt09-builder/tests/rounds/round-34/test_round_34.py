def test_profile_self_cost_query():
    from stackprofile import Profile,profile_self_time
    assert profile_self_time(Profile([(["a","b"],.5)]),"a")==0
