def test_round_08():
    from channelkit import basis_matrix
    assert basis_matrix(2, 3, 1, 2) == [[0, 0, 0], [0, 0, 1]]
    assert basis_matrix(2, 2, 0, 0) == [[1, 0], [0, 0]]
    try: basis_matrix(2, 2, 2, 0)
    except ValueError: pass
    else: assert False
