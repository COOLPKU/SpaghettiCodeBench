def test_mt10_round_39(tmp_path, capsys):
    from profilerpt import load_report
    import pytest
    path = tmp_path / 'bad'
    path.write_text('{')
    with pytest.raises(ValueError, match='cannot load report'):
        load_report(path)
    with pytest.raises(ValueError, match='cannot load report'):
        load_report(tmp_path / 'absent')
