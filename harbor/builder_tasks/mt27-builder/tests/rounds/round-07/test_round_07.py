def test_round_07():
    from channelkit import matrix_multiply
    assert matrix_multiply([[1, 2], [3, 4]], [[2], [1]]) == [[4], [10]]
    assert matrix_multiply([[1, 0]], [[0, 1], [1, 0]]) == [[0, 1]]
    try: matrix_multiply([[1, 2]], [[1, 2]])
    except ValueError: pass
    else: assert False
