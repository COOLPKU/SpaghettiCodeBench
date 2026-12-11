def test_mt10_round_35(tmp_path, capsys):
    from profilerpt import main
    import json
    source = tmp_path / 'input.json'; output = tmp_path / 'out.txt'
    source.write_text(json.dumps({'frames':[{'function':'work','file':'app.py','line':2,'time':1}]}))
    assert main([str(source), '-o', str(output)]) == 0
    assert 'work' in output.read_text()
