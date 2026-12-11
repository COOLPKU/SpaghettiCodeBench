def test_mt10_round_7(tmp_path):
    from profilerpt import summarize, make_report
    assert summarize(make_report([{'function':'a','file':'x','line':1,'time':0}]))['frame_count'] == 1
