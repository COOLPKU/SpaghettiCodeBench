def test_mt10_round_12(tmp_path):
    from profilerpt import filter_function, make_report
    assert [f['function'] for f in filter_function(make_report([{'function':'a'},{'function':'b'}]),'b')['frames']] == ['b']
