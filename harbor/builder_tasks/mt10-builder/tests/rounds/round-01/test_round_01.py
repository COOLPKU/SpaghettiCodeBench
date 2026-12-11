def test_mt10_round_1(tmp_path):
    from profilerpt import make_frame
    assert make_frame('main', 'app.py', 3, 1.25)['frames'][0]['function'] == 'main'
