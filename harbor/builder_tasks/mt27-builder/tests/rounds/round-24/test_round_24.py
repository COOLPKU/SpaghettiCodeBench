def test_round_24():
    from channelkit import apply_kraus, depolarizing_probability_channel
    ops = depolarizing_probability_channel(0.75)
    out = apply_kraus([[1, 0], [0, 0]], ops)
    assert abs(out[0][0]-0.5) < 1e-10 and abs(out[1][1]-0.5) < 1e-10
    assert abs(out[0][1]) < 1e-10 and abs(out[1][0]) < 1e-10
    try: depolarizing_probability_channel(-0.5)
    except ValueError: pass
    else: assert False
