def test_round_37():
    from channelkit import action_on_basis
    images = action_on_basis([[[0, 1], [1, 0]]], 2)
    assert images[0][0] == [[0, 0], [0, 1]] and images[0][1] == [[0, 0], [1, 0]]
    assert images[1][0] == [[0, 1], [0, 0]]
    try: action_on_basis([[[0, 1], [1, 0]]], 3)
    except ValueError: pass
    else: assert False
