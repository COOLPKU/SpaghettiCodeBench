def test_mt10_round_2(tmp_path):
    from profilerpt import report_duration, make_frame
    assert report_duration(make_frame('f','x',1,2.5)) == 2.5
