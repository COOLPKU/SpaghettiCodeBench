def test_round_35(tmp_path, monkeypatch):
    from isortconfig import discover_config
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / "pyproject.toml").write_text("[tool.isort]\nline_length = 97\n", encoding="utf-8")
    assert discover_config("~").line_length == 97
