def test_round_21():
    from channelkit import kraus_to_choi, apply_choi
    j = kraus_to_choi([[[0, 1], [1, 0]]])
    assert apply_choi(j, [[1, 0], [0, 0]], 2) == [[0, 0], [0, 1]]
    assert apply_choi(kraus_to_choi([[ [1, 0], [0, 1] ]]), [[2, 0], [0, 5]], 2) == [[2, 0], [0, 5]]
