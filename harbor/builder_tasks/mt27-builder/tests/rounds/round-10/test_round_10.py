def test_round_10():
    from channelkit import kraus_dimensions
    assert kraus_dimensions([[[1, 0]], [[0, 1]]]) == (2, 1)
    assert kraus_dimensions([[[1, 0], [0, 1]]]) == (2, 2)
    try: kraus_dimensions([[[1]], [[1, 0]]])
    except ValueError: pass
    else: assert False
