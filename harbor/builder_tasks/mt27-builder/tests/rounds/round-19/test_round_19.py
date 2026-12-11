def test_round_19():
    from channelkit import identity_matrix, kraus_to_choi, choi_to_superoperator, superoperator_to_choi
    j = kraus_to_choi([[[0, 1], [1, 0]]])
    assert superoperator_to_choi(choi_to_superoperator(j, 2, 2), 2, 2) == j
    try: superoperator_to_choi(identity_matrix(4), 3, 2)
    except ValueError: pass
    else: assert False
