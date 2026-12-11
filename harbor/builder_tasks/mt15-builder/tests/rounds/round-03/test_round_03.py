def test_round_03(tmp_path):
    from importtidy import organize
    source = '\"\"\"docs\"\"\"\nimport zeta\nimport alpha\n'
    output = organize(source)
    assert output == '\"\"\"docs\"\"\"\nimport alpha\nimport zeta\n'
    namespace = {}
    exec(output.replace('import alpha\nimport zeta\n', ''), namespace)
    assert namespace['__doc__'] == 'docs'
