def test_round_11(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    config = load_config()
    with pytest.raises(TypeError):
        config.provenance["line_length"] = "explicit"
