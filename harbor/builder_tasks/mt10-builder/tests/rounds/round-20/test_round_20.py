def test_mt10_round_20(tmp_path):
    from profilerpt import render_json, make_report
    assert 'café' in render_json(make_report([{'function':'café'}]))
