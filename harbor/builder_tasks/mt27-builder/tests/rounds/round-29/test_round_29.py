def test_round_29():
    from channelkit import adjoint_kraus
    assert adjoint_kraus([[[1, 2j]]]) == [[[1], [-2j]]]
    assert adjoint_kraus([[[0, 1], [1, 0]]]) == [[[0, 1], [1, 0]]]
    try: adjoint_kraus([])
    except ValueError: pass
    else: assert False
