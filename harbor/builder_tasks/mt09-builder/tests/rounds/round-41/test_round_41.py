def test_profile_records_are_copied():
    from stackprofile import Profile,profile_records
    assert profile_records(Profile([(["a"],1)]))==[(( "a",),1.0)]
