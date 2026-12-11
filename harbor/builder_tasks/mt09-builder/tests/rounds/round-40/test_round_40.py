def test_profile_distinct_stacks():
    from stackprofile import Profile,profile_distinct_stacks
    assert profile_distinct_stacks(Profile([(["a"],1),(["a"],2),(["b"],1)]))==2
