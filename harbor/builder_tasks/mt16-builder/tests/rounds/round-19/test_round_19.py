def test_round_19(tmp_path, monkeypatch):
    from isortconfig import load_config_file
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool.isort]\nline_length = 91\n", encoding="utf-8")
    assert load_config_file(path).line_length == 91
