def test_round_20():
    from channelkit import identity_matrix, apply_superoperator
    s = [[1, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1]]
    assert apply_superoperator(s, [[2, 0], [0, 3]], 2) == [[2, 0], [0, 3]]
    assert apply_superoperator(identity_matrix(4), [[1, 2j], [3, 4]], 2) == [[1, 2j], [3, 4]]
    try: apply_superoperator(s, [[1, 0]], 2)
    except ValueError: pass
    else: assert False
