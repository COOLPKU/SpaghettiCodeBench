def test_round_12(tmp_path):
    from importtidy import organize
    source = 'import zeta\nimport beta\n\n# next\nimport omega\nimport alpha\n'
    expected = 'import beta\nimport zeta\n\n# next\nimport alpha\nimport omega\n'
    assert organize(source) == expected
