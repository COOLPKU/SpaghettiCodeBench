def test_round_18(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    with pytest.raises(TypeError):
        load_config().differences({"line_length": 1})
