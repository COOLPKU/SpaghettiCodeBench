def test_profile_merge_preserves_records():
    from stackprofile import Profile,merge_profiles
    assert len(merge_profiles(Profile([(["a"],1)]),Profile([(["b"],2)]))["samples"])==2
