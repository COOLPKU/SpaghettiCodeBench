def test_mt10_round_22(tmp_path):
    from profilerpt import render_json, make_report
    assert render_json({'z':1,'a':2},sort_keys=False).startswith('{\"z\"')
