def test_round_38():
    from channelkit import dephasing_channel, amplitude_damping_channel, validate_channel
    assert validate_channel(dephasing_channel(2), 2, 2) == (2, 2)
    assert validate_channel(dephasing_channel(3)) == (3, 3)
    try: validate_channel(amplitude_damping_channel(0.5), 2, 3)
    except ValueError: pass
    else: assert False
    try: validate_channel([[[1, 0], [0, 0]]])
    except ValueError: pass
    else: assert False
