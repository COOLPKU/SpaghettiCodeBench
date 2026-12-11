import pytest


def test_iter_jsonl_decodes_and_reports_physical_lines(tmp_path):
    import json
    from datashelf import DataRoot, JSONLDecodeError

    (tmp_path / "valid.jsonl").write_text(
        json.dumps({"id": 1}) + "\n" + json.dumps([1, 2]) + "\n", encoding="utf-8"
    )
    (tmp_path / "bad.jsonl").write_text(json.dumps({"id": 1}) + "\nnot-json\n", encoding="utf-8")
    (tmp_path / "blank.jsonl").write_text(json.dumps({"id": 1}) + "\n\n", encoding="utf-8")
    root = DataRoot(tmp_path)

    assert list(root.iter_jsonl("valid.jsonl")) == [{"id": 1}, [1, 2]]
    with pytest.raises(JSONLDecodeError) as error:
        list(root.iter_jsonl("bad.jsonl"))
    assert error.value.line_number == 2
    assert isinstance(error.value.cause, ValueError)
    assert error.value.__cause__ is error.value.cause

    with pytest.raises(JSONLDecodeError) as error:
        list(root.iter_jsonl("blank.jsonl"))
    assert error.value.line_number == 2
