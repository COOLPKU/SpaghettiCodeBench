def test_profile_json_is_deterministic():
    from stackprofile import Profile,profile_json
    p=Profile([(["a"],.5)])
    assert profile_json(p)==profile_json(p) and " " not in profile_json(p)
