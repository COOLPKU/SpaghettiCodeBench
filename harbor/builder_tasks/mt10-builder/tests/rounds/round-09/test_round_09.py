def test_mt10_round_9(tmp_path):
    from profilerpt import summarize, make_report
    r=make_report([{'function':'a','time':1},{'function':'a','time':2}])
    assert summarize(r)['function_times'] == {'a':3}
