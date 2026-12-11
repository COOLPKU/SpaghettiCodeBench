import pytest


def test_jsonl_batches_have_a_short_final_batch(tmp_path):
    from datashelf import DataRoot

    (tmp_path / "records.jsonl").write_text("{}\n[]\n1\n", encoding="utf-8")
    (tmp_path / "empty.jsonl").write_text("", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.jsonl_batches("records.jsonl", 2)) == [[{}, []], [1]]
    assert list(root.jsonl_batches("empty.jsonl", 2)) == []
    with pytest.raises(ValueError):
        list(root.jsonl_batches("records.jsonl", -1))
