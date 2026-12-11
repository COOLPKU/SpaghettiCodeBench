def test_round_05(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    assert load_config().wrap_length == 0
    with pytest.raises(ValueError):
        load_config(explicit={"wrap_length": -1})
