def test_round_27(tmp_path):
    from importtidy import needs_organizing
    assert needs_organizing('import zeta\nimport alpha\n') is True
    assert needs_organizing('import alpha\nimport zeta\n') is False
