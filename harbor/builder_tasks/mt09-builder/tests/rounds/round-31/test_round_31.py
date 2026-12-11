def test_profile_report_uses_tree():
    from stackprofile import Profile,profile_report
    assert profile_report(Profile([(["a"],1)]))[0]["name"]=="<root>"
