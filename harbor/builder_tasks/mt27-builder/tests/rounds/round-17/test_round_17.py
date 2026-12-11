def test_round_17():
    from channelkit import dephasing_channel, kraus_to_choi
    j = kraus_to_choi([[[1, 0], [0, 1]]])
    assert j[0][0] == 1 and j[0][3] == 1 and j[3][0] == 1 and j[3][3] == 1
    assert j[1][1] == 0 and j[1][2] == 0
    assert kraus_to_choi(dephasing_channel(1)) == [[1]]
