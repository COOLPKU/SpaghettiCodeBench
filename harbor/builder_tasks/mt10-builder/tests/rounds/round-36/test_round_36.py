def test_mt10_round_36(tmp_path, capsys):
    from profilerpt import main
    import json
    source = tmp_path / 'input.json'
    frames = [{'function':n,'file':'app.py','line':1,'time':t} for n,t in [('keep',1),('drop',2)]]
    source.write_text(json.dumps({'frames':frames}))
    assert main([str(source), '--function', 'keep']) == 0
    output = capsys.readouterr().out
    assert 'keep' in output and 'drop' not in output
