def test_round_15(tmp_path):
    from importtidy import organize
    assert organize('import zeta\nimport alpha') == 'import alpha\nimport zeta'
    assert organize('import zeta\nimport alpha\n') == 'import alpha\nimport zeta\n'
