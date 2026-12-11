def test_round_11():
    from channelkit import unitary_channel
    u = [[0, 1], [1, 0]]
    ops = unitary_channel(u)
    assert ops == [u]
    ops[0][0][0] = 9
    assert u[0][0] == 0
    try: unitary_channel([[1, 1], [0, 1]])
    except ValueError: pass
    else: assert False
