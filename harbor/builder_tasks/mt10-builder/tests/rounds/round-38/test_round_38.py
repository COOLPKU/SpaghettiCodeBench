def test_mt10_round_38(tmp_path, capsys):
    from profilerpt import write_report, make_report
    import pytest
    path = tmp_path / 'out.json'
    write_report(path, make_report([]), 'json', exclusive=True)
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        write_report(path, make_report([]), 'json', exclusive=True)
    assert path.read_bytes() == before
