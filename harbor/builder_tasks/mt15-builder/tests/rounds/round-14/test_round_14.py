def test_round_14(tmp_path):
    from importtidy import organize
    source = 'import zeta\nimport alpha\nanswer = 7\nimport omega\nimport beta\n'
    assert organize(source) == 'import alpha\nimport zeta\nanswer = 7\nimport beta\nimport omega\n'
