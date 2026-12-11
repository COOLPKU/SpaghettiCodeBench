def test_round_01():
    from channelkit import matrix_dimension
    assert matrix_dimension(3) == 3
    for bad in (0, -1, True):
        try: matrix_dimension(bad)
        except ValueError: pass
        else: assert False
