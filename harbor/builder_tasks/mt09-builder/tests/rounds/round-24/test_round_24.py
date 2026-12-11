def test_total_duration_includes_duplicates():
    from stackprofile import Profile,total_duration
    assert total_duration(Profile([(["a"],.2),(["a"],.3)]) )==.5
