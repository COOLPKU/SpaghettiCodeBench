def test_round_18():
    from channelkit import identity_matrix, kraus_to_choi, choi_to_superoperator
    j = kraus_to_choi([[[1, 0], [0, 1]]])
    assert choi_to_superoperator(j, 2, 2) == identity_matrix(4)
    try: choi_to_superoperator(j, 2, 3)
    except ValueError: pass
    else: assert False
