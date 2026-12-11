def test_mt10_round_19(tmp_path):
    from profilerpt import render_json, make_report
    import json
    assert json.loads(render_json(make_report([{'function':'x'}])))['frames'][0]['function']=='x'
