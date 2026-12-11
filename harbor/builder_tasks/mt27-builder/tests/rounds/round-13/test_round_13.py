def test_round_13():
    from channelkit import apply_kraus, depolarizing_channel
    ops = depolarizing_channel(2)
    assert len(ops) == 4
    out = apply_kraus([[1, 0], [0, 0]], ops)
    assert abs(out[0][0]-0.5) < 1e-12 and abs(out[1][1]-0.5) < 1e-12
    out = apply_kraus([[0, 1], [1, 0]], ops)
    assert abs(out[0][0]) < 1e-12 and abs(out[0][1]) < 1e-12
