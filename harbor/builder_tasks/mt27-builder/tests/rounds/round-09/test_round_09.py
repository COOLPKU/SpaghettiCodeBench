def test_round_09():
    from channelkit import apply_kraus
    assert apply_kraus([[1, 0], [0, 0]], [[[0, 1], [1, 0]]]) == [[0, 0], [0, 1]]
    assert apply_kraus([[1, 0], [0, 0]], [[[1, 0], [0, 0]], [[0, 0], [0, 1]]]) == [[1, 0], [0, 0]]
    try: apply_kraus([[1]], [])
    except ValueError: pass
    else: assert False
