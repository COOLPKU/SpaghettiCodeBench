import pytest


def test_read_json_decodes_one_document(tmp_path):
    import json
    from datashelf import DataRoot

    (tmp_path / "data.json").write_text(json.dumps({"a": [1, 2]}), encoding="utf-8")
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.read_json("data.json") == {"a": [1, 2]}
    with pytest.raises(json.JSONDecodeError):
        root.read_json("bad.json")
