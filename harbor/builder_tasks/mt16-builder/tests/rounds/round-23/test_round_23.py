def test_round_23(tmp_path, monkeypatch):
    from isortconfig import load_config
    first = tmp_path / "a.json"
    second = tmp_path / "b.json"
    first.write_text('{"line_length": 100, "force_single_line": true}', encoding="utf-8")
    second.write_text('{"line_length": 81}', encoding="utf-8")
    config = load_config(settings_files=[first, second])
    assert config.line_length == 81 and config.force_single_line is True
