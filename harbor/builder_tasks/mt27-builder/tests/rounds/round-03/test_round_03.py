def test_round_03():
    from channelkit import diagonal_matrix
    assert diagonal_matrix([2, 3]) == [[2, 0], [0, 3]]
    assert diagonal_matrix([1j]) == [[1j]]
    try: diagonal_matrix([])
    except ValueError: pass
    else: assert False
