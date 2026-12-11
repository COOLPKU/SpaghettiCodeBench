def test_round_01(tmp_path, monkeypatch):
    from isortconfig import load_config
    assert load_config().line_length == 79
