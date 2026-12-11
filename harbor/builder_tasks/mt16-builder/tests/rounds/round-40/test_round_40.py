def test_round_40(tmp_path, monkeypatch):
    from isortconfig import load_config
    config = load_config(explicit={"profile": "google, compact"})
    assert config.force_single_line is True
    assert config.line_length == 88
    assert config.provenance["line_length"] == "compact profile"
