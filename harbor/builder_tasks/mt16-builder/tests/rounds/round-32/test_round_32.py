def test_round_32(tmp_path, monkeypatch):
    from isortconfig import discover_config
    (tmp_path / "pyproject.toml").write_text("[tool.isort]\nline_length = 93\n", encoding="utf-8")
    assert discover_config(tmp_path).line_length == 93
