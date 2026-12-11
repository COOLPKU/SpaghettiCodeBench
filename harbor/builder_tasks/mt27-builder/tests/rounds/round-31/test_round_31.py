def test_round_31():
    from channelkit import dephasing_channel, bit_flip_channel, amplitude_damping_channel, is_unital
    assert is_unital(dephasing_channel(2))
    assert not is_unital(amplitude_damping_channel(0.5))
    assert is_unital(bit_flip_channel(0.3))
    try: is_unital([])
    except ValueError: pass
    else: assert False
