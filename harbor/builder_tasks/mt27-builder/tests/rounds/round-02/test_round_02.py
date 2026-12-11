def test_round_02():
    from channelkit import identity_matrix
    assert identity_matrix(2) == [[1, 0], [0, 1]]
    assert identity_matrix(1) == [[1]]
    try: identity_matrix(0)
    except ValueError: pass
    else: assert False
