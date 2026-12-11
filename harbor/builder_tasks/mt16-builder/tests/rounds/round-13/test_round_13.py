def test_round_13(tmp_path, monkeypatch):
    import json
    from isortconfig import load_config
    config = load_config(explicit={"skip": ("b", "a")})
    data = config.to_dict()
    assert data["skip"] == ["b", "a"]
    json.dumps(data)
