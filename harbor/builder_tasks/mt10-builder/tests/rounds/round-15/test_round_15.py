def test_mt10_round_15(tmp_path):
    from profilerpt import order_frames, make_report
    assert [f['function'] for f in order_frames(make_report([{'function':'a','time':1},{'function':'b','time':2}]))['frames']] == ['b','a']
