def test_round_02(tmp_path, monkeypatch):
    from isortconfig import load_config
    assert load_config().profile == "default"
