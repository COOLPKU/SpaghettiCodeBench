def test_round_10(tmp_path):
    from importtidy import organize
    output = organize('import zeta  # keep z\nimport alpha  # keep a\n')
    assert output == 'import alpha  # keep a\nimport zeta  # keep z\n'
