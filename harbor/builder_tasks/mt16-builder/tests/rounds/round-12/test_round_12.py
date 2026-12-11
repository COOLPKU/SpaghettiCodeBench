def test_round_12(tmp_path, monkeypatch):
    from isortconfig import load_config
    config = load_config(explicit={"line_length": 88})
    data = config.to_dict()
    assert data["line_length"] == 88
    data["line_length"] = 1
    assert config.line_length == 88
