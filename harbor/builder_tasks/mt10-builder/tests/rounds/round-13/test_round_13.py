def test_mt10_round_13(tmp_path):
    from profilerpt import filter_file, make_report
    assert len(filter_file(make_report([{'file':'a.py'},{'file':'b.txt'}]),'.py')['frames']) == 1
