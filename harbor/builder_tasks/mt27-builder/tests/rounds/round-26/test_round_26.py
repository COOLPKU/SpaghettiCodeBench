def test_round_26():
    from channelkit import apply_kraus, computational_measurement
    instrument = computational_measurement(2)
    assert sorted(instrument) == [0, 1]
    assert apply_kraus([[1, 2], [3, 4]], instrument[1]) == [[0, 0], [0, 4]]
    total = [[sum(a[i][j] for a in (apply_kraus([[1, 2], [3, 4]], instrument[k]) for k in instrument)) for j in range(2)] for i in range(2)]
    assert total == [[1, 0], [0, 4]]
