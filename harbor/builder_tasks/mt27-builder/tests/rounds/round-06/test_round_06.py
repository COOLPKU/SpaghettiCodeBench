def test_round_06():
    from channelkit import matrix_trace
    assert matrix_trace([[1, 2], [3, 4]]) == 5
    assert matrix_trace([[2j]]) == 2j
    try: matrix_trace([[1, 2]])
    except ValueError: pass
    else: assert False
