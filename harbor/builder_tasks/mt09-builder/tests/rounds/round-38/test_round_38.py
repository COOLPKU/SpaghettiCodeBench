def test_profile_empty_constructor():
    from stackprofile import profile_empty
    assert profile_empty()["samples"]==[]
