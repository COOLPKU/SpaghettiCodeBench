def test_profile_hit_query():
    from stackprofile import Profile,profile_hits
    assert profile_hits(Profile([(["a"],1),(["a"],2)]),"a")==2
