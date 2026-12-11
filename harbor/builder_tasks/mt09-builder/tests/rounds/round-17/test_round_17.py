def test_profile_mapping_roundtrip():
    from stackprofile import Profile,profile_mapping,profile_from_mapping
    p=Profile([(["f"],.25)])
    assert profile_from_mapping(profile_mapping(p))["samples"]==p["samples"]
