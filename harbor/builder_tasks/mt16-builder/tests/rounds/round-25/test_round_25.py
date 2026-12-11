def test_round_25(tmp_path, monkeypatch):
    from isortconfig import from_env
    config = from_env(environ={"ISORT_LINE_LENGTH": "89", "OTHER": "1"})
    assert config.line_length == 89
