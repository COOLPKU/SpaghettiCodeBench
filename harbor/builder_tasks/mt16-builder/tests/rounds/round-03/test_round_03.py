def test_round_03(tmp_path, monkeypatch):
    from isortconfig import load_config
    assert load_config(explicit={"line_length": 88}).line_length == 88
