def test_round_09(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    with pytest.raises(ValueError):
        load_config(explicit={"typo": 1})
