def test_round_40():
    from channelkit import dephasing_channel, kraus_to_choi, choi_trace
    assert choi_trace(kraus_to_choi([[[1, 0], [0, 1]]])) == 2
    assert choi_trace(kraus_to_choi(dephasing_channel(3))) == 3
    try: choi_trace([[1, 2]])
    except ValueError: pass
    else: assert False
