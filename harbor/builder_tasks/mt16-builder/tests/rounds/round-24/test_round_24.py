def test_round_24(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    path = tmp_path / "a.json"
    path.write_text('{"line_length": 100}', encoding="utf-8")
    with pytest.raises(ValueError):
        load_config(settings_files=(path,), settings_path=tmp_path)
