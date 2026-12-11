def test_copy_profile_independent():
    from stackprofile import Profile,copy_profile
    p=Profile([(["a"],1)]); q=copy_profile(p)
    assert q==p and q is not p
