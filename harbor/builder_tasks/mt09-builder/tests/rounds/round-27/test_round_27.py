def test_merge_profiles_iterable():
    from stackprofile import Profile,merge_profiles
    assert len(merge_profiles([Profile([(["a"],1)]),Profile([(["b"],1)])])["samples"])==2
