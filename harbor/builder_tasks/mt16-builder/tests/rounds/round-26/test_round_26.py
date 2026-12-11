def test_round_26(tmp_path, monkeypatch):
    from isortconfig import from_env
    config = from_env(environ={"SORT_LINE_LENGTH": "99"}, prefix="SORT_", line_length=77)
    assert config.line_length == 77
    assert config.provenance["line_length"] == "explicit"
