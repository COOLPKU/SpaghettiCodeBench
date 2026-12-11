def test_round_15(tmp_path, monkeypatch):
    from isortconfig import load_config
    base = load_config(explicit={"line_length": 90})
    new = base.with_overrides(line_length=72)
    assert (base.line_length, new.line_length) == (90, 72)
