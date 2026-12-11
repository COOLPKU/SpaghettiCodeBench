def test_round_12():
    from channelkit import apply_kraus, dephasing_channel
    assert apply_kraus([[1, 2j], [3, 4]], dephasing_channel(2)) == [[1, 0], [0, 4]]
    assert dephasing_channel(3)[2] == [[0, 0, 0], [0, 0, 0], [0, 0, 1]]
    try: dephasing_channel(0)
    except ValueError: pass
    else: assert False
