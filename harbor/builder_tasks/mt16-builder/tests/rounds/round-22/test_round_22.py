def test_round_22(tmp_path, monkeypatch):
    from isortconfig import load_config_file
    path = tmp_path / "pyproject.toml"
    path.write_text("[tool.isort]\nline_length = 92\n", encoding="utf-8")
    config = load_config_file(path)
    assert config.config_file == str(path)
    assert config.provenance["line_length"] == str(path)
