def test_round_23():
    from channelkit import apply_kraus, phase_flip_channel
    ops = phase_flip_channel(0.25)
    out = apply_kraus([[0, 1], [1, 0]], ops)
    assert abs(out[0][1]-0.5) < 1e-12 and abs(out[1][0]-0.5) < 1e-12
    out = apply_kraus([[1, 0], [0, 0]], ops)
    assert abs(out[0][0]-1) < 1e-12 and abs(out[1][1]) < 1e-12
    try: phase_flip_channel([0.5])
    except ValueError: pass
    else: assert False
