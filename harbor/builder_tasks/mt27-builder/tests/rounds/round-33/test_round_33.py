def test_round_33():
    from channelkit import normalize_state_trace
    assert normalize_state_trace([[2, 0], [0, 2]]) == [[0.5, 0], [0, 0.5]]
    assert normalize_state_trace([[3]]) == [[1.0]]
    try: normalize_state_trace([[0]])
    except ValueError: pass
    else: assert False
