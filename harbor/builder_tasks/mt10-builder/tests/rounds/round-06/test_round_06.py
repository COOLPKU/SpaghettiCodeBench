def test_mt10_round_6(tmp_path):
    from profilerpt import make_report, make_report
    assert [f['function'] for f in make_report([{'function':'a'},{'function':'b'}])['frames']] == ['a','b']
