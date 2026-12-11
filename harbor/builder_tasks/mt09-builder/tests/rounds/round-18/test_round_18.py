def test_profile_json_roundtrip():
    from stackprofile import Profile,profile_to_json,profile_from_json
    assert profile_from_json(profile_to_json(Profile([(["f"],.5)])))["samples"]==[(( "f",),.5)]
