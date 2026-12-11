def test_mt10_round_37(tmp_path, capsys):
    from profilerpt import main
    import json
    source = tmp_path / 'input.json'
    frames = [{'function':n,'file':'app.py','line':1,'time':t} for n,t in [('slow',1),('fast',3),('mid',2)]]
    source.write_text(json.dumps({'frames':frames}))
    assert main([str(source), '--top', '1']) == 0
    output = capsys.readouterr().out
    assert 'fast' in output and 'slow' not in output and 'mid' not in output
