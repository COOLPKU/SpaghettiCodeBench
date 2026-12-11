def test_round_25():
    from channelkit import apply_kraus, amplitude_damping_channel
    out = apply_kraus([[0, 0], [0, 1]], amplitude_damping_channel(0.36))
    assert abs(out[0][0]-0.36) < 1e-10 and abs(out[1][1]-0.64) < 1e-10
    out = apply_kraus([[1, 0], [0, 0]], amplitude_damping_channel(0.36))
    assert out == [[1, 0], [0, 0]]
