def test_round_17(tmp_path, monkeypatch):
    from isortconfig import load_config
    config = load_config(explicit={"line_length": 80})
    assert config.differences(config.with_overrides(line_length=90)) == {"line_length": (80, 90)}
