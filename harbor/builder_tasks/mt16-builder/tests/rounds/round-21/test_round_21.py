def test_round_21(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config_file
    path = tmp_path / "bad.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ValueError):
        load_config_file(path)
