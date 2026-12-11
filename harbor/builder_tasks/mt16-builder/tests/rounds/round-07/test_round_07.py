def test_round_07(tmp_path, monkeypatch):
    from isortconfig import load_config
    assert load_config(file_values={"line_length": 90}).line_length == 90
    assert load_config(file_values={"line_length": 90}, explicit={"line_length": 82}).line_length == 82
