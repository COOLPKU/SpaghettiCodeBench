def test_mt10_round_41(tmp_path):
    from profilerpt import build_parser, make_report
    assert 'profile report' in build_parser().description.lower()
