def test_mt10_round_8(tmp_path):
    from profilerpt import summarize, make_report
    assert summarize(make_report([{'function':'a','file':'x','line':1,'time':.2},{'function':'b','file':'x','line':2,'time':.3}]))['total_time'] == .5
