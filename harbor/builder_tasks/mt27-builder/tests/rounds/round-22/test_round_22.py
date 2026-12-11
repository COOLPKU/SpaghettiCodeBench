def test_round_22():
    from channelkit import apply_kraus, bit_flip_channel
    ops = bit_flip_channel(0.25)
    out = apply_kraus([[1, 0], [0, 0]], ops)
    assert abs(out[0][0]-0.75) < 1e-12 and abs(out[1][1]-0.25) < 1e-12
    assert bit_flip_channel(0)[1] == [[0, 0], [0, 0]]
    for bad in (-0.1, 1.5, True):
        try: bit_flip_channel(bad)
        except ValueError: pass
        else: assert False
