def test_mt10_round_21(tmp_path):
    from profilerpt import render_json, make_report
    assert '\n' in render_json(make_report([]), indent=2)
