def test_round_28(tmp_path, monkeypatch):
    from isortconfig import from_env
    monkeypatch.setenv("ISORT_LINE_LENGTH", "95")
    assert from_env().line_length == 95
