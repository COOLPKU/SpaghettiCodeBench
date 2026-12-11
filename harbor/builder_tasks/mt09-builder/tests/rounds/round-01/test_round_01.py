def test_aggregate_weighted_sums_duration():
    from stackprofile import aggregate_weighted
    assert aggregate_weighted([(["a"],.25),(["a"],.5)]) == {("a",):.75}
