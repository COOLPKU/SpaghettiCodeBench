import pytest


def test_iter_jsonl_nonblank_skips_whitespace_lines(tmp_path):
    from datashelf import DataRoot, JSONLDecodeError

    (tmp_path / "rows.jsonl").write_text(
        '{"id": 1}\n  \n\t\n{"id": 2}\n', encoding="utf-8"
    )
    (tmp_path / "bad.jsonl").write_text("  \nnope\n", encoding="utf-8")
    root = DataRoot(tmp_path)
    assert list(root.iter_jsonl_nonblank("rows.jsonl")) == [{"id": 1}, {"id": 2}]
    with pytest.raises(JSONLDecodeError) as error:
        list(root.iter_jsonl_nonblank("bad.jsonl"))
    assert error.value.line_number == 2
