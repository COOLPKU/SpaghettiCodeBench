def test_duration_filter_upper_bound():
    from stackprofile import Profile,filter_duration
    assert len(filter_duration(Profile([(["a"],.25),(["b"],.5)]),0,.25)["samples"])==1
