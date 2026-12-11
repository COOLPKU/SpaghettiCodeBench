def test_round_35():
    from channelkit import frobenius_norm_squared
    assert frobenius_norm_squared([[1, 1j], [2, 0]]) == 6
    assert frobenius_norm_squared([[3]]) == 9
    try: frobenius_norm_squared([])
    except ValueError: pass
    else: assert False
