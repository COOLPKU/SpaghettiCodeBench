def test_round_01(tmp_path):
    from importtidy import organize
    source = 'import zeta\nimport alpha\n'
    output = organize(source)
    assert output == 'import alpha\nimport zeta\n'
    compile(output, '<organized>', 'exec')
