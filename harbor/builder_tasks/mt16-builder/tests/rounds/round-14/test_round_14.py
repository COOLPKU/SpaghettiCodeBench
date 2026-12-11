def test_round_14(tmp_path, monkeypatch):
    from isortconfig import Config
    config = Config.from_mapping({"line_length": 88})
    assert config.line_length == 88
    assert config.provenance["line_length"] == "explicit"
