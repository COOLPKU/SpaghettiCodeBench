def test_mt10_round_10(tmp_path):
    from profilerpt import function_summary, make_report
    assert function_summary(make_report([{'function':'b','time':1},{'function':'a','time':2}])) == [('a',2),('b',1)]
