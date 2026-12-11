import pytest


def test_read_jsonl_collects_records(tmp_path):
    from datashelf import DataRoot, JSONLDecodeError

    (tmp_path / "valid.jsonl").write_text('{"id": 1}\n{"id": 2}\n', encoding="utf-8")
    (tmp_path / "bad.jsonl").write_text("nope\n", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert root.read_jsonl("valid.jsonl") == [{"id": 1}, {"id": 2}]
    with pytest.raises(JSONLDecodeError):
        root.read_jsonl("bad.jsonl")
