def test_round_36():
    from channelkit import identity_matrix, diagonal_matrix, apply_superoperator, identity_superoperator
    assert identity_superoperator(2) == identity_matrix(4)
    assert apply_superoperator(identity_superoperator(3), diagonal_matrix([1, 2, 3]), 3) == diagonal_matrix([1, 2, 3])
