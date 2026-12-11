def test_mt10_round_11(tmp_path):
    from profilerpt import function_summary, make_report
    assert function_summary(make_report([{'function':'a','time':2},{'function':'b','time':1}]), limit=1) == [('a',2)]
