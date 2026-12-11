def test_round_34(tmp_path, monkeypatch):
    import pytest
    from isortconfig import discover_config
    for bad in (0, -1, True, "2"):
        with pytest.raises(ValueError):
            discover_config(tmp_path, depth=bad)
