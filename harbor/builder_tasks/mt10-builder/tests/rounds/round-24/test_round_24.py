def test_mt10_round_24(tmp_path):
    from profilerpt import render_speedscope, make_report
    import json
    p=json.loads(render_speedscope(make_report([{'function':'f','time':2}])))['profiles'][0]
    assert p['samples']==[[0]] and p['weights']==[2]
