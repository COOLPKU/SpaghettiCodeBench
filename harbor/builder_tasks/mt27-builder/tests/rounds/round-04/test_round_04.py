def test_round_04():
    from channelkit import adjoint
    assert adjoint([[1+2j, 3]]) == [[1-2j], [3]]
    assert adjoint([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]
    try: adjoint([[1], [2, 3]])
    except ValueError: pass
    else: assert False
