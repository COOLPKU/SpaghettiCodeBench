def test_round_10(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    config = load_config()
    with pytest.raises(TypeError):
        config.values["line_length"] = 1
