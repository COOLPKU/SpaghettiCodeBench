def test_mt10_round_23(tmp_path, capsys):
    from profilerpt import render_speedscope, make_report
    import json
    frame = {'function':'f','file':'x.py','line':3,'time':2}
    value = json.loads(render_speedscope(make_report([frame])))
    assert value['shared']['frames'][0]['name'].split(' (', 1)[0] == 'f'
