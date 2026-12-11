def test_empty_profile_tree():
    from stackprofile import Profile,profile_tree
    assert profile_tree(Profile())["hits"]==0
