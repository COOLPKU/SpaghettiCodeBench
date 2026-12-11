def test_duration_filter_is_inclusive():
    from stackprofile import Profile,filter_duration
    assert filter_duration(Profile([(["a"],.25),(["b"],.5)]),.5)["samples"]==[(( "b",),.5)]
