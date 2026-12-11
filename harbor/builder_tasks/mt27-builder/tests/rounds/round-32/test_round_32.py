def test_round_32():
    from channelkit import matrix_trace, maximally_mixed_state
    assert maximally_mixed_state(2) == [[0.5, 0], [0, 0.5]]
    assert maximally_mixed_state(4)[2] == [0, 0, 0.25, 0]
    assert abs(matrix_trace(maximally_mixed_state(5))-1) < 1e-12
