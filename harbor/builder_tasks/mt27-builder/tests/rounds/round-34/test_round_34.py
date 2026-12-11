def test_round_34():
    from channelkit import identity_matrix, diagonal_matrix, partial_trace_second
    assert partial_trace_second([[1, 0, 0, 0], [0, 2, 3, 0], [0, 4, 5, 0], [0, 0, 0, 6]], 2, 2) == [[3, 0], [0, 11]]
    assert partial_trace_second(identity_matrix(6), 2, 3) == diagonal_matrix([3, 3])
    try: partial_trace_second(identity_matrix(4), 3, 2)
    except ValueError: pass
    else: assert False
