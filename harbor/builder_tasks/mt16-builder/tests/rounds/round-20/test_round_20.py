def test_round_20(tmp_path, monkeypatch):
    from isortconfig import load_config_file
    path = tmp_path / "isort.json"
    path.write_text('{"line_length": 99, "profile": "black"}', encoding="utf-8")
    config = load_config_file(path)
    assert config.line_length == 99 and config.profile == "black"
