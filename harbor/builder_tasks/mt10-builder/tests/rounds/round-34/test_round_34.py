def test_mt10_round_34(tmp_path, capsys):
    from profilerpt import main
    import json
    source = tmp_path / 'input.json'
    source.write_text(json.dumps({'frames':[{'function':'work','file':'app.py','line':2,'time':1}]}))
    assert main([str(source)]) == 0
    assert 'work' in capsys.readouterr().out
