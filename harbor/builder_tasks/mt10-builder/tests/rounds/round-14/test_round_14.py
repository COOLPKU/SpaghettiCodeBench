def test_mt10_round_14(tmp_path):
    from profilerpt import filter_min_time, make_report
    assert [f['time'] for f in filter_min_time(make_report([{'time':.1},{'time':.5}]),.5)['frames']] == [.5]
