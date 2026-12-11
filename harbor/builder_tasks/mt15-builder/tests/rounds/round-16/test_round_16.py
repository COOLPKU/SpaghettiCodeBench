def test_round_16(tmp_path):
    from importtidy import organize
    assert organize('import zeta\r\nimport alpha\r\n') == 'import alpha\r\nimport zeta\r\n'
