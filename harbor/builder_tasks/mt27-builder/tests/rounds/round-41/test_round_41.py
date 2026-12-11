def test_round_41():
    from channelkit import identity_matrix, apply_kraus, dephasing_channel, channel_power
    x = [[0, 1], [1, 0]]
    assert apply_kraus([[1, 0], [0, 0]], channel_power([x], 2)) == [[1, 0], [0, 0]]
    assert channel_power([x], 0) == [identity_matrix(2)]
    assert len(channel_power(dephasing_channel(2), 3)) == 8
    for bad in (-1, True, 1.5):
        try: channel_power([x], bad)
        except ValueError: pass
        else: assert False
