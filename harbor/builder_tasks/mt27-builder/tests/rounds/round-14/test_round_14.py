def test_round_14():
    from channelkit import dephasing_channel, kraus_completeness
    assert kraus_completeness(dephasing_channel(2)) == [[1, 0], [0, 1]]
    assert kraus_completeness([[[0.5, 0], [0, 0.5]]]) == [[0.25, 0], [0, 0.25]]
    try: kraus_completeness([])
    except ValueError: pass
    else: assert False
