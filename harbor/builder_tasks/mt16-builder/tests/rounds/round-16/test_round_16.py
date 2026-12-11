def test_round_16(tmp_path, monkeypatch):
    import pytest
    from isortconfig import load_config
    with pytest.raises(ValueError):
        load_config().with_overrides(typo=1)
